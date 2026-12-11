import base64
import hashlib
import hmac
import json
import logging
import re
import uuid
from decimal import Decimal

import requests
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import (
    ActivityLog,
    Booking,
    CashfreeWebhookEvent,
    CustomerProfile,
    Notification,
    Payment,
    Sale,
    Vehicle,
    VehicleStatusLog,
)

logger = logging.getLogger(__name__)


def _get_cashfree_config():
    app_id = (getattr(settings, 'CASHFREE_APP_ID', '') or '').strip()
    secret_key = (getattr(settings, 'CASHFREE_SECRET_KEY', '') or '').strip()
    env = (getattr(settings, 'CASHFREE_ENV', 'sandbox') or 'sandbox').strip().lower()
    api_version = (getattr(settings, 'CASHFREE_API_VERSION', '2025-01-01') or '2025-01-01').strip()
    return app_id, secret_key, env, api_version


def is_cashfree_configured():
    app_id, secret_key, _, _ = _get_cashfree_config()
    if not app_id or not secret_key:
        return False
    if 'YOUR_' in app_id.upper() or 'YOUR_' in secret_key.upper():
        return False
    return True


def _cashfree_base_url(env):
    return 'https://api.cashfree.com/pg' if env == 'production' else 'https://sandbox.cashfree.com/pg'


def _cashfree_headers():
    app_id, secret_key, _, api_version = _get_cashfree_config()
    return {
        'x-api-version': api_version,
        'x-client-id': app_id,
        'x-client-secret': secret_key,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }


def _sanitized_phone(raw_phone):
    digits = re.sub(r'\D', '', raw_phone or '')
    if len(digits) > 10:
        digits = digits[-10:]
    return digits if len(digits) == 10 else '9820011223'


def _user_payload(user):
    profile = getattr(user, 'customer_profile', None)
    full_name = f'{user.first_name} {user.last_name}'.strip() or user.username
    return {
        'id': user.pk,
        'name': full_name,
        'email': user.email,
        'phone': profile.phone if profile else '',
        'role': 'admin' if user.is_staff else 'user',
    }


def _calculate_booking_amount(vehicle, plan_type, plan_value):
    """Calculate authoritative INR booking/purchase amount strictly on the backend."""
    token_amounts = getattr(settings, 'BOOKING_TOKEN_AMOUNTS', [50000, 100000, 250000])
    down_pcts = getattr(settings, 'BOOKING_DOWNPAYMENT_PCTS', [10, 20, 30, 50])

    if plan_type == 'token':
        try:
            amt = int(plan_value)
        except (TypeError, ValueError):
            return None, None, 'Invalid token amount selection.'
        if amt not in token_amounts:
            return None, None, 'Selected token amount is not permitted.'
        return Decimal(amt), 'Token Reservation', None

    if plan_type == 'downpayment':
        try:
            pct = int(plan_value)
        except (TypeError, ValueError):
            return None, None, 'Invalid down payment percentage.'
        if pct not in down_pcts:
            return None, None, 'Selected down payment percentage is not permitted.'
        amt = (vehicle.selling_price * Decimal(pct) / Decimal(100)).quantize(Decimal('1'))
        return amt, f'{pct}% Down Payment', None

    if plan_type == 'full':
        amt = vehicle.selling_price.quantize(Decimal('1'))
        return amt, 'Full Purchase', None

    return None, None, 'Unsupported booking plan type.'


def _extract_cashfree_method(cf_payment):
    method_obj = cf_payment.get('payment_method') or {}
    if isinstance(method_obj, dict) and method_obj:
        key = next(iter(method_obj.keys()))
        return f'Cashfree ({key.upper()})'
    group = cf_payment.get('payment_group') or ''
    if group:
        return f'Cashfree ({str(group).upper()})'
    return 'Cashfree'


def _sync_cashfree_order_status(booking, payment):
    """
    Fetch authoritative order and payment status from Cashfree PG API,
    validate amount, and update Payment + Booking inside transaction.atomic().
    """
    _, _, env, _ = _get_cashfree_config()
    base = _cashfree_base_url(env)
    headers = _cashfree_headers()
    order_id = payment.cashfree_order_id

    order_resp = requests.get(f'{base}/orders/{order_id}', headers=headers, timeout=15)
    if order_resp.status_code != 200:
        logger.warning('Cashfree order status lookup failed (%s): %s', order_resp.status_code, order_resp.text[:300])
        return {
            'verified': False,
            'state': 'PENDING',
            'message': 'Unable to reach Cashfree to confirm order status yet. Please recheck shortly.',
        }

    order_json = order_resp.json()
    cf_order_status = str(order_json.get('order_status') or '').upper()
    cf_order_amount = Decimal(str(order_json.get('order_amount') or '0'))

    payments_resp = requests.get(f'{base}/orders/{order_id}/payments', headers=headers, timeout=15)
    cf_payments = payments_resp.json() if payments_resp.status_code == 200 and isinstance(payments_resp.json(), list) else []

    latest_cf_pay = cf_payments[0] if cf_payments else {}
    success_cf_pay = next((p for p in cf_payments if str(p.get('payment_status') or '').upper() == 'SUCCESS'), None)
    failed_cf_pay = next((p for p in cf_payments if str(p.get('payment_status') or '').upper() in ('FAILED', 'USER_DROPPED', 'CANCELLED')), None)

    with transaction.atomic():
        locked_booking = Booking.objects.select_for_update().select_related('vehicle').get(pk=booking.pk)
        locked_payment = Payment.objects.select_for_update().get(pk=payment.pk)
        locked_vehicle = Vehicle.objects.select_for_update().get(pk=locked_booking.vehicle_id)

        if locked_payment.status == Payment.STATUS_SUCCESS and locked_payment.payment_verified:
            return {
                'verified': True,
                'state': 'SUCCESS',
                'message': 'Payment already verified.',
            }

        if cf_order_status == 'PAID' or success_cf_pay:
            cf_pay = success_cf_pay or latest_cf_pay
            paid_amt = Decimal(str(cf_pay.get('payment_amount') or cf_order_amount or '0'))
            if paid_amt.quantize(Decimal('1')) != locked_payment.amount.quantize(Decimal('1')):
                locked_payment.status = Payment.STATUS_FAILED
                locked_payment.refund_reason = f'Amount mismatch: expected ₹{locked_payment.amount}, got ₹{paid_amt}'
                locked_payment.save(update_fields=['status', 'refund_reason'])
                locked_booking.payment_status = Booking.PAY_FAILED
                locked_booking.save(update_fields=['payment_status'])
                return {
                    'verified': False,
                    'state': 'FAILED',
                    'message': 'Paid amount did not match server-calculated booking amount.',
                }

            # For Full Purchase, verify vehicle is still available & no other sale exists
            if locked_booking.booking_type == 'Full Purchase':
                if locked_vehicle.status == Vehicle.STATUS_SOLD or Sale.objects.filter(vehicle=locked_vehicle, status=Sale.STATUS_COMPLETED).exists():
                    locked_payment.status = Payment.STATUS_FAILED
                    locked_payment.refund_reason = 'Vehicle already sold to another customer.'
                    locked_payment.save(update_fields=['status', 'refund_reason'])
                    locked_booking.payment_status = Booking.PAY_FAILED
                    locked_booking.booking_status = Booking.BOOK_CANCELLED
                    locked_booking.save(update_fields=['payment_status', 'booking_status'])
                    return {
                        'verified': False,
                        'state': 'FAILED',
                        'message': 'This vehicle has already been purchased by another customer.',
                    }

            cf_pay_id = str(cf_pay.get('cf_payment_id') or '')
            method_label = _extract_cashfree_method(cf_pay)

            locked_payment.status = Payment.STATUS_SUCCESS
            locked_payment.payment_verified = True
            locked_payment.cashfree_payment_id = cf_pay_id
            locked_payment.payment_method = method_label
            locked_payment.save(update_fields=['status', 'payment_verified', 'cashfree_payment_id', 'payment_method'])

            locked_booking.payment_status = Booking.PAY_SUCCESS
            if locked_booking.booking_type == 'Full Purchase':
                locked_booking.booking_status = Booking.BOOK_COMPLETED
                old_status = locked_vehicle.status
                locked_vehicle.status = Vehicle.STATUS_SOLD
                locked_vehicle.save(update_fields=['status'])
                VehicleStatusLog.objects.create(
                    vehicle=locked_vehicle,
                    old_status=old_status,
                    new_status=Vehicle.STATUS_SOLD,
                    changed_by=locked_booking.customer,
                    note=f'Full purchase verified via Cashfree ({locked_booking.booking_code})',
                )
                Sale.objects.get_or_create(
                    vehicle=locked_vehicle,
                    defaults={
                        'booking': locked_booking,
                        'buyer': locked_booking.customer,
                        'seller_dealer': locked_vehicle.dealer.business_name if locked_vehicle.dealer else 'VELOCITY MOTORS',
                        'sale_price': locked_vehicle.selling_price,
                        'booking_date': locked_booking.booking_date,
                        'completion_date': timezone.now(),
                        'status': Sale.STATUS_COMPLETED,
                    },
                )
            else:
                locked_booking.booking_status = Booking.BOOK_CONFIRMED
            locked_booking.save(update_fields=['payment_status', 'booking_status'])

            Notification.objects.create(
                title=f'Cashfree Payment Verified ({locked_booking.booking_code})',
                message=f'{locked_booking.customer.email} paid ₹{int(locked_booking.booking_amount):,} via {method_label} for {locked_vehicle.full_name}.',
                category='Booking',
            )
            ActivityLog.objects.create(
                actor=locked_booking.customer,
                action_type='CASHFREE_PAYMENT_VERIFIED',
                description=f'Verified Cashfree order {order_id} ({cf_pay_id}) for {locked_booking.booking_code}.',
            )
            return {
                'verified': True,
                'state': 'SUCCESS',
                'message': 'Payment verified successfully.',
            }

        cf_pay_status = str((failed_cf_pay or latest_cf_pay).get('payment_status') or '').upper()
        if cf_order_status in ('TERMINATED', 'EXPIRED') or cf_pay_status == 'FAILED':
            locked_payment.status = Payment.STATUS_FAILED
            if failed_cf_pay and failed_cf_pay.get('cf_payment_id'):
                locked_payment.cashfree_payment_id = str(failed_cf_pay['cf_payment_id'])
            locked_payment.save(update_fields=['status', 'cashfree_payment_id'])
            locked_booking.payment_status = Booking.PAY_FAILED
            locked_booking.save(update_fields=['payment_status'])
            err_msg = (failed_cf_pay or {}).get('payment_message') or 'Payment failed in Cashfree Sandbox.'
            return {'verified': False, 'state': 'FAILED', 'message': err_msg}

        if cf_pay_status in ('USER_DROPPED', 'CANCELLED'):
            locked_payment.status = Payment.STATUS_CANCELLED
            locked_payment.save(update_fields=['status'])
            locked_booking.payment_status = Booking.PAY_FAILED
            locked_booking.save(update_fields=['payment_status'])
            return {'verified': False, 'state': 'CANCELLED', 'message': 'Payment was cancelled before completion.'}

    return {
        'verified': False,
        'state': 'PENDING',
        'message': 'Payment verification is pending with Cashfree. Please recheck status.',
    }


# ==================== CUSTOMER SESSION AUTH BRIDGE ====================

@csrf_exempt
@require_POST
def api_auth_login(request):
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    email = str(payload.get('email') or '').strip().lower()
    password = str(payload.get('password') or '')
    if not email or not password:
        return JsonResponse({'error': 'Email and password are required.'}, status=400)

    matched = User.objects.filter(email__iexact=email).first()
    if not matched:
        return JsonResponse({'error': 'Invalid email or password.'}, status=401)

    user = authenticate(request, username=matched.username, password=password)
    if not user:
        return JsonResponse({'error': 'Invalid email or password.'}, status=401)

    login(request, user)
    return JsonResponse({'user': _user_payload(user)})


@csrf_exempt
@require_POST
def api_auth_register(request):
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    name = str(payload.get('name') or '').strip()
    email = str(payload.get('email') or '').strip().lower()
    phone = str(payload.get('phone') or '').strip()
    password = str(payload.get('password') or '')

    if not name or not email or len(password) < 6:
        return JsonResponse({'error': 'Name, valid email, and password (6+ chars) are required.'}, status=400)

    if User.objects.filter(email__iexact=email).exists():
        return JsonResponse({'error': 'An account with this email already exists.'}, status=400)

    parts = name.split(None, 1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ''
    base_username = email.split('@')[0][:20] or 'client'
    username = f'{base_username}_{uuid.uuid4().hex[:6]}'

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )
    CustomerProfile.objects.create(user=user, phone=phone)
    login(request, user)
    return JsonResponse({'user': _user_payload(user)}, status=201)


@csrf_exempt
@require_POST
def api_auth_logout(request):
    logout(request)
    return JsonResponse({'ok': True})


@require_GET
def api_auth_me(request):
    if not request.user.is_authenticated:
        return JsonResponse({'authenticated': False}, status=401)
    return JsonResponse({'authenticated': True, 'user': _user_payload(request.user)})


# ==================== CASHFREE SANDBOX PAYMENT APIS ====================

@csrf_exempt
@require_POST
def api_create_order(request):
    """
    Create a pending Booking + Payment and Cashfree Sandbox Order server-side.
    Never trusts client-supplied prices or amounts.
    """
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required. Please sign in to book a vehicle.'}, status=401)

    if not is_cashfree_configured():
        return JsonResponse({
            'error': 'Cashfree Sandbox credentials are not configured. Set CASHFREE_APP_ID and CASHFREE_SECRET_KEY in .env.'
        }, status=503)

    _, _, env, _ = _get_cashfree_config()
    if env != 'sandbox':
        return JsonResponse({'error': 'Only Cashfree Sandbox mode (CASHFREE_ENV=sandbox) is permitted.'}, status=400)

    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'Invalid JSON request body.'}, status=400)

    vehicle_ref = str(payload.get('vehicle_id') or '').strip()
    plan_type = str(payload.get('plan_type') or 'token').strip().lower()
    plan_value = payload.get('plan_value', 100000)

    if not vehicle_ref:
        return JsonResponse({'error': 'Vehicle identifier is required.'}, status=400)

    vehicle = Vehicle.objects.select_related('brand', 'dealer').filter(slug=vehicle_ref).first()
    if not vehicle and vehicle_ref.isdigit():
        vehicle = Vehicle.objects.select_related('brand', 'dealer').filter(pk=int(vehicle_ref)).first()

    if not vehicle:
        return JsonResponse({'error': 'Selected vehicle was not found.'}, status=404)

    if vehicle.status != Vehicle.STATUS_AVAILABLE:
        return JsonResponse({
            'error': f'This vehicle is currently {vehicle.status} and cannot be booked online.'
        }, status=400)

    amount_inr, booking_type, err_msg = _calculate_booking_amount(vehicle, plan_type, plan_value)
    if err_msg:
        return JsonResponse({'error': err_msg}, status=400)

    if amount_inr < Decimal('1'):
        return JsonResponse({'error': 'Minimum payable amount is ₹1.'}, status=400)

    profile = getattr(request.user, 'customer_profile', None)
    cust_name = f'{request.user.first_name} {request.user.last_name}'.strip() or request.user.username
    cust_phone = _sanitized_phone(profile.phone if profile else '')

    with transaction.atomic():
        # Reuse existing pending order for the same customer, vehicle, and plan
        existing_booking = (
            Booking.objects.select_for_update()
            .filter(
                customer=request.user,
                vehicle=vehicle,
                payment_status=Booking.PAY_PENDING,
                booking_status=Booking.BOOK_PENDING,
                booking_type=booking_type,
                booking_amount=amount_inr,
            )
            .first()
        )
        if existing_booking:
            existing_payment = existing_booking.payments.filter(
                status=Payment.STATUS_PENDING
            ).exclude(cashfree_order_id='').exclude(payment_session_id='').first()
            if existing_payment:
                return JsonResponse({
                    'booking_id': existing_booking.pk,
                    'booking_code': existing_booking.booking_code,
                    'order_id': existing_payment.cashfree_order_id,
                    'payment_session_id': existing_payment.payment_session_id,
                    'amount': float(amount_inr),
                    'currency': 'INR',
                    'cashfree_env': env,
                    'booking_type': booking_type,
                    'vehicle': {
                        'id': vehicle.slug,
                        'name': vehicle.full_name,
                        'price_display': vehicle.price_display,
                        'image': vehicle.image_url,
                    },
                    'customer': _user_payload(request.user),
                })

        booking = Booking.objects.create(
            customer=request.user,
            vehicle=vehicle,
            dealer=vehicle.dealer,
            booking_type=booking_type,
            booking_amount=amount_inr,
            payment_status=Booking.PAY_PENDING,
            booking_status=Booking.BOOK_PENDING,
            notes=f'Online Cashfree checkout initiated ({booking_type}).',
        )

        cf_order_id = f'VM_CF_{booking.pk}_{uuid.uuid4().hex[:8].upper()}'
        return_url = request.build_absolute_uri(f'/payments/return/?order_id={cf_order_id}')
        notify_url = request.build_absolute_uri('/api/payments/webhook/')

        cf_payload = {
            'order_id': cf_order_id,
            'order_amount': float(amount_inr),
            'order_currency': 'INR',
            'customer_details': {
                'customer_id': f'vm_cust_{request.user.pk}',
                'customer_name': cust_name,
                'customer_email': request.user.email or f'client_{request.user.pk}@velocitymotors.in',
                'customer_phone': cust_phone,
            },
            'order_meta': {
                'return_url': return_url,
                'notify_url': notify_url,
            },
            'order_note': f'{booking_type}: {vehicle.full_name} ({booking.booking_code})',
        }

        try:
            cf_resp = requests.post(
                f'{_cashfree_base_url(env)}/orders',
                headers=_cashfree_headers(),
                json=cf_payload,
                timeout=15,
            )
            cf_data = cf_resp.json()
            if cf_resp.status_code not in (200, 201) or not cf_data.get('payment_session_id'):
                raise ValueError(cf_data.get('message') or f'Cashfree order API error ({cf_resp.status_code}).')
        except Exception as exc:
            booking.payment_status = Booking.PAY_FAILED
            booking.booking_status = Booking.BOOK_CANCELLED
            booking.notes = f'Cashfree order creation error: {exc}'
            booking.save(update_fields=['payment_status', 'booking_status', 'notes'])
            logger.error('Cashfree create-order failed: %s', exc)
            return JsonResponse({'error': str(exc) or 'Failed to create Cashfree Order.'}, status=502)

        Payment.objects.create(
            transaction_id=f'VM-TXN-{uuid.uuid4().hex[:10].upper()}',
            booking=booking,
            customer=request.user,
            amount=amount_inr,
            gateway_amount=amount_inr,
            currency='INR',
            payment_method='Cashfree',
            cashfree_order_id=cf_data['order_id'],
            payment_session_id=cf_data['payment_session_id'],
            payment_verified=False,
            status=Payment.STATUS_PENDING,
        )

    return JsonResponse({
        'booking_id': booking.pk,
        'booking_code': booking.booking_code,
        'order_id': cf_data['order_id'],
        'payment_session_id': cf_data['payment_session_id'],
        'amount': float(amount_inr),
        'currency': 'INR',
        'cashfree_env': env,
        'booking_type': booking_type,
        'vehicle': {
            'id': vehicle.slug,
            'name': vehicle.full_name,
            'price_display': vehicle.price_display,
            'image': vehicle.image_url,
        },
        'customer': _user_payload(request.user),
    })


@csrf_exempt
@require_POST
def api_verify_payment(request):
    """Verify Cashfree order & payment status via Cashfree's backend API."""
    if not request.user.is_authenticated:
        return JsonResponse({'verified': False, 'error': 'Authentication required.'}, status=401)

    if not is_cashfree_configured():
        return JsonResponse({'verified': False, 'error': 'Cashfree credentials are not configured.'}, status=503)

    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'verified': False, 'error': 'Invalid JSON request body.'}, status=400)

    booking_id = payload.get('booking_id')
    order_id = str(payload.get('order_id') or '').strip()
    if not booking_id or not order_id:
        return JsonResponse({'verified': False, 'error': 'booking_id and order_id are required.'}, status=400)

    booking = Booking.objects.select_related('vehicle').filter(pk=booking_id, customer=request.user).first()
    if not booking:
        return JsonResponse({'verified': False, 'error': 'Booking record not found.'}, status=404)

    payment = Payment.objects.filter(booking=booking, customer=request.user, cashfree_order_id=order_id).first()
    if not payment:
        return JsonResponse({'verified': False, 'error': 'Matching Cashfree order not found.'}, status=404)

    result = _sync_cashfree_order_status(booking, payment)
    booking.refresh_from_db()
    payment.refresh_from_db()

    status_code = 200 if result['state'] in ('SUCCESS', 'PENDING') else 400
    return JsonResponse({
        'verified': result['verified'],
        'state': result['state'],
        'message': result['message'],
        'booking_id': booking.pk,
        'booking_code': booking.booking_code,
        'order_id': payment.cashfree_order_id,
        'payment_id': payment.cashfree_payment_id,
        'payment_method': payment.payment_method,
        'booking_type': booking.booking_type,
        'booking_amount': float(booking.booking_amount),
        'payment_status': booking.payment_status,
        'booking_status': booking.booking_status,
        'vehicle_name': booking.vehicle.full_name,
        'payment_date': payment.payment_date.strftime('%d %b %Y, %I:%M %p'),
    }, status=status_code)


@require_GET
def page_payment_return(request):
    """
    Receive Cashfree return redirect, fetch authoritative status from Cashfree
    on the backend (never trusting redirect params), and render status page.
    """
    order_id = str(request.GET.get('order_id') or '').strip()
    context = {
        'order_id': order_id,
        'state': 'PENDING',
        'message': 'Verifying payment with Cashfree...',
        'booking': None,
        'payment': None,
    }

    if not order_id:
        context['state'] = 'FAILED'
        context['message'] = 'Missing Cashfree order reference in return URL.'
        return render(request, 'payment_return.html', context)

    payment = Payment.objects.select_related('booking', 'booking__vehicle', 'customer').filter(
        cashfree_order_id=order_id
    ).first()
    if not payment:
        context['state'] = 'FAILED'
        context['message'] = 'Order reference was not found.'
        return render(request, 'payment_return.html', context)

    if request.user.is_authenticated and payment.customer_id != request.user.pk and not request.user.is_staff:
        context['state'] = 'FAILED'
        context['message'] = 'Access denied for this booking.'
        return render(request, 'payment_return.html', context)

    if is_cashfree_configured():
        result = _sync_cashfree_order_status(payment.booking, payment)
        payment.refresh_from_db()
        payment.booking.refresh_from_db()
        context['state'] = result['state']
        context['message'] = result['message']
    else:
        context['state'] = 'FAILED'
        context['message'] = 'Cashfree credentials are not configured.'

    context['booking'] = payment.booking
    context['payment'] = payment
    return render(request, 'payment_return.html', context)


@csrf_exempt
@require_POST
def api_payment_webhook(request):
    """
    Verify Cashfree webhook signature (HMAC-SHA256 of timestamp + raw_body using Secret Key)
    and process payment events idempotently.
    """
    _, secret_key, _, _ = _get_cashfree_config()
    if not secret_key or 'YOUR_' in secret_key.upper():
        return JsonResponse({'error': 'Cashfree secret key is not configured.'}, status=503)

    signature = (request.headers.get('x-webhook-signature') or '').strip()
    timestamp = (request.headers.get('x-webhook-timestamp') or '').strip()
    raw_body = request.body

    if not signature or not timestamp or not raw_body:
        return JsonResponse({'error': 'Missing webhook signature, timestamp, or body.'}, status=400)

    signed_payload = timestamp.encode('utf-8') + raw_body
    expected_sig = base64.b64encode(
        hmac.new(secret_key.encode('utf-8'), signed_payload, hashlib.sha256).digest()
    ).decode('utf-8')

    if not hmac.compare_digest(expected_sig, signature):
        return JsonResponse({'error': 'Invalid Cashfree webhook signature.'}, status=400)

    try:
        payload = json.loads(raw_body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'Invalid JSON webhook payload.'}, status=400)

    event_type = str(payload.get('type') or payload.get('event') or 'UNKNOWN')
    data = payload.get('data') or {}
    order_obj = data.get('order') or {}
    pay_obj = data.get('payment') or {}

    cf_order_id = str(order_obj.get('order_id') or '')
    cf_payment_id = str(pay_obj.get('cf_payment_id') or '')
    event_id = (
        (request.headers.get('x-idempotency-key') or '').strip()
        or str(payload.get('event_time') or '') + f':{event_type}:{cf_order_id}:{cf_payment_id}'
    )[:120]

    with transaction.atomic():
        wh_row, created = CashfreeWebhookEvent.objects.get_or_create(
            event_id=event_id,
            defaults={
                'event_type': event_type,
                'cashfree_order_id': cf_order_id,
                'cashfree_payment_id': cf_payment_id,
                'status': 'processing',
            },
        )
        if not created:
            return JsonResponse({'status': 'already_processed', 'event_id': event_id})

        payment = Payment.objects.select_for_update().select_related('booking', 'booking__vehicle').filter(
            cashfree_order_id=cf_order_id
        ).first()
        if not payment:
            wh_row.status = 'ignored_unknown_order'
            wh_row.save(update_fields=['status'])
            return JsonResponse({'status': 'ignored', 'reason': 'order_not_found'})

        booking = Booking.objects.select_for_update().get(pk=payment.booking_id)

        if event_type == 'PAYMENT_SUCCESS_WEBHOOK' or str(pay_obj.get('payment_status') or '').upper() == 'SUCCESS':
            if payment.status != Payment.STATUS_SUCCESS:
                paid_amt = Decimal(str(pay_obj.get('payment_amount') or order_obj.get('order_amount') or '0'))
                if paid_amt.quantize(Decimal('1')) != payment.amount.quantize(Decimal('1')):
                    wh_row.status = 'rejected_amount_mismatch'
                    wh_row.save(update_fields=['status'])
                    return JsonResponse({'error': 'Webhook amount mismatch.'}, status=400)

                payment.status = Payment.STATUS_SUCCESS
                payment.payment_verified = True
                if cf_payment_id:
                    payment.cashfree_payment_id = cf_payment_id
                payment.payment_method = _extract_cashfree_method(pay_obj)
                payment.save(update_fields=['status', 'payment_verified', 'cashfree_payment_id', 'payment_method'])

                booking.payment_status = Booking.PAY_SUCCESS
                booking.booking_status = Booking.BOOK_COMPLETED if booking.booking_type == 'Full Purchase' else Booking.BOOK_CONFIRMED
                booking.save(update_fields=['payment_status', 'booking_status'])

            wh_row.status = 'processed_success'
            wh_row.save(update_fields=['status'])

        elif event_type in ('PAYMENT_FAILED_WEBHOOK', 'PAYMENT_USER_DROPPED_WEBHOOK'):
            if payment.status == Payment.STATUS_PENDING:
                payment.status = Payment.STATUS_CANCELLED if 'DROPPED' in event_type else Payment.STATUS_FAILED
                if cf_payment_id:
                    payment.cashfree_payment_id = cf_payment_id
                payment.save(update_fields=['status', 'cashfree_payment_id'])

                booking.payment_status = Booking.PAY_FAILED
                booking.save(update_fields=['payment_status'])
                wh_row.status = 'processed_failed'
            else:
                wh_row.status = 'ignored_already_terminal'
            wh_row.save(update_fields=['status'])
        else:
            wh_row.status = 'ignored_unhandled_event'
            wh_row.save(update_fields=['status'])

    return JsonResponse({'status': 'ok', 'event_id': event_id})


@require_GET
def api_payment_status(request, booking_id):
    """Return verified payment and booking status for the authenticated customer."""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required.'}, status=401)

    booking = Booking.objects.select_related('vehicle', 'customer').prefetch_related('payments').filter(pk=booking_id).first()
    if not booking:
        return JsonResponse({'error': 'Booking not found.'}, status=404)

    if booking.customer_id != request.user.pk and not request.user.is_staff:
        return JsonResponse({'error': 'Forbidden.'}, status=403)

    latest_payment = booking.payments.first()
    if latest_payment and latest_payment.status == Payment.STATUS_PENDING and latest_payment.cashfree_order_id and is_cashfree_configured():
        _sync_cashfree_order_status(booking, latest_payment)
        booking.refresh_from_db()
        latest_payment.refresh_from_db()

    return JsonResponse({
        'booking_id': booking.pk,
        'booking_code': booking.booking_code,
        'vehicle_id': booking.vehicle.slug,
        'vehicle_name': booking.vehicle.full_name,
        'vehicle_price': booking.vehicle.price_display,
        'booking_type': booking.booking_type,
        'booking_amount': float(booking.booking_amount),
        'booking_status': booking.booking_status,
        'payment_status': booking.payment_status,
        'cashfree_order_id': latest_payment.cashfree_order_id if latest_payment else '',
        'cashfree_payment_id': latest_payment.cashfree_payment_id if latest_payment else '',
        'payment_verified': latest_payment.payment_verified if latest_payment else False,
        'payment_method': latest_payment.payment_method if latest_payment else '',
    })


@require_GET
def api_my_bookings(request):
    """Return all MySQL bookings & payment history (Cashfree + preserved Razorpay) for the customer."""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required.'}, status=401)

    bookings = (
        Booking.objects.filter(customer=request.user)
        .select_related('vehicle', 'vehicle__brand')
        .prefetch_related('payments')
    )
    items = []
    for b in bookings:
        p = b.payments.first()
        items.append({
            'booking_id': b.pk,
            'booking_code': b.booking_code,
            'vehicle_id': b.vehicle.slug,
            'vehicle_name': b.vehicle.full_name,
            'vehicle_price': b.vehicle.price_display,
            'booking_type': b.booking_type,
            'booking_amount': float(b.booking_amount),
            'booking_status': b.booking_status,
            'payment_status': p.status if p else b.payment_status,
            'cashfree_order_id': p.cashfree_order_id if p else '',
            'cashfree_payment_id': p.cashfree_payment_id if p else '',
            'razorpay_order_id': p.razorpay_order_id if p else '',
            'razorpay_payment_id': p.razorpay_payment_id if p else '',
            'payment_method': p.payment_method if p else '',
            'payment_verified': p.payment_verified if p else False,
            'booking_date': b.booking_date.strftime('%d %b %Y, %I:%M %p'),
        })
    return JsonResponse({'bookings': items})
