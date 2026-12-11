import csv
from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import admin_required
from .models import (
    ActivityLog,
    Booking,
    CustomerProfile,
    DealerProfile,
    Enquiry,
    Notification,
    Payment,
    Review,
    Sale,
    TestDriveRequest,
    Vehicle,
    VehicleBrand,
    VehicleStatusLog,
    WebsiteSetting,
)
from .views_admin_core import _build_chart_payload, _log_activity


# ==================== CUSTOMERS, DEALERS, SELLERS, ADMIN USERS ====================

@admin_required
def customer_list_view(request):
    q = request.GET.get('q', '').strip()
    qs = User.objects.filter(is_staff=False, is_superuser=False).select_related('customer_profile').annotate(
        booking_count=Count('bookings', distinct=True)
    )
    if q:
        qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    paginator = Paginator(qs.order_by('-date_joined'), 12)
    return render(request, 'admin_panel/customers.html', {
        'page_title': 'Customer Management',
        'page_obj': paginator.get_page(request.GET.get('page')),
        'q': q,
    })


@admin_required
def customer_detail_view(request, pk):
    customer = get_object_or_404(User, pk=pk, is_staff=False, is_superuser=False)
    profile, _ = CustomerProfile.objects.get_or_create(user=customer)

    if request.method == 'POST':
        customer.first_name = request.POST.get('first_name', '').strip()
        customer.last_name = request.POST.get('last_name', '').strip()
        customer.email = request.POST.get('email', customer.email).strip()
        customer.save()
        profile.phone = request.POST.get('phone', '').strip()
        profile.city = request.POST.get('city', '').strip()
        profile.save()
        _log_activity(request.user, 'Customer Updated', f'Updated profile for {customer.email}.')
        messages.success(request, 'Customer profile updated.')
        return redirect('admin_panel:customer_detail', pk=customer.pk)

    return render(request, 'admin_panel/customer_detail.html', {
        'page_title': customer.get_full_name() or customer.username,
        'customer': customer,
        'profile': profile,
        'bookings': Booking.objects.filter(customer=customer).select_related('vehicle'),
        'purchases': Sale.objects.filter(buyer=customer).select_related('vehicle'),
        'enquiries': Enquiry.objects.filter(email__iexact=customer.email).select_related('vehicle'),
    })


@admin_required
@require_POST
def customer_toggle_block(request, pk):
    customer = get_object_or_404(User, pk=pk, is_staff=False, is_superuser=False)
    profile, _ = CustomerProfile.objects.get_or_create(user=customer)
    profile.is_blocked = not profile.is_blocked
    profile.save()
    customer.is_active = not profile.is_blocked
    customer.save()
    state = 'Blocked' if profile.is_blocked else 'Activated'
    _log_activity(request.user, 'Customer Account Status', f'{customer.email} -> {state}.')
    messages.success(request, f'Customer account {state.lower()}.')
    return redirect(request.META.get('HTTP_REFERER', '/admin-panel/customers/'))


@admin_required
def dealer_list_view(request):
    status_filter = request.GET.get('status', '')
    q = request.GET.get('q', '').strip()
    qs = DealerProfile.objects.annotate(
        total_vehicles=Count('vehicles', distinct=True),
        sold_vehicles=Count('vehicles', filter=Q(vehicles__status=Vehicle.STATUS_SOLD), distinct=True),
    )
    if status_filter:
        qs = qs.filter(verification_status=status_filter)
    if q:
        qs = qs.filter(Q(business_name__icontains=q) | Q(dealer_name__icontains=q) | Q(location__icontains=q))
    return render(request, 'admin_panel/dealers.html', {
        'page_title': 'Dealer Management',
        'dealers': qs.order_by('-created_at'),
        'status_filter': status_filter,
        'q': q,
    })


@admin_required
def dealer_detail_view(request, pk):
    dealer = get_object_or_404(DealerProfile, pk=pk)
    vehicles = Vehicle.objects.filter(dealer=dealer)
    return render(request, 'admin_panel/dealer_detail.html', {
        'page_title': dealer.business_name,
        'dealer': dealer,
        'vehicles': vehicles,
        'metrics': {
            'total_listings': vehicles.count(),
            'available': vehicles.filter(status__in=[Vehicle.STATUS_AVAILABLE, Vehicle.STATUS_APPROVED]).count(),
            'sold': vehicles.filter(status=Vehicle.STATUS_SOLD).count(),
            'enquiries': Enquiry.objects.filter(dealer=dealer).count(),
            'completed_bookings': Booking.objects.filter(dealer=dealer, booking_status=Booking.BOOK_COMPLETED).count(),
        },
    })


@admin_required
@require_POST
def dealer_verify_action(request, pk):
    dealer = get_object_or_404(DealerProfile, pk=pk)
    new_status = request.POST.get('verification_status', '')
    valid = {c[0] for c in DealerProfile.VERIFICATION_CHOICES}
    if new_status in valid:
        dealer.verification_status = new_status
        dealer.save()
        _log_activity(request.user, 'Dealer Verification', f'{dealer.business_name} -> {new_status}.')
        messages.success(request, f'{dealer.business_name} marked as {new_status}.')
    return redirect(request.META.get('HTTP_REFERER', '/admin-panel/dealers/'))


@admin_required
def seller_list_view(request):
    seller_vehicles = Vehicle.objects.filter(dealer__isnull=True).select_related('brand', 'category', 'submitted_by')
    return render(request, 'admin_panel/sellers.html', {
        'page_title': 'Private Sellers',
        'seller_vehicles': seller_vehicles,
    })


@admin_required
def admin_users_view(request):
    admins = User.objects.filter(Q(is_staff=True) | Q(is_superuser=True)).order_by('-is_superuser', 'username')
    return render(request, 'admin_panel/admin_users.html', {
        'page_title': 'Administrator Accounts',
        'admins': admins,
    })


# ==================== BOOKINGS, PAYMENTS, SALES, REFUNDS ====================

@admin_required
def booking_list_view(request):
    status = request.GET.get('status', '')
    qs = Booking.objects.select_related('customer', 'vehicle', 'vehicle__brand', 'dealer')
    if status:
        qs = qs.filter(booking_status=status)
    paginator = Paginator(qs, 12)
    return render(request, 'admin_panel/bookings.html', {
        'page_title': 'Booking Management',
        'page_obj': paginator.get_page(request.GET.get('page')),
        'status_filter': status,
        'status_choices': [c[0] for c in Booking.BOOKING_STATUS_CHOICES],
    })


@admin_required
@require_POST
def booking_action_view(request, pk):
    action = request.POST.get('action', '')
    with transaction.atomic():
        booking = get_object_or_404(Booking.objects.select_for_update(), pk=pk)
        vehicle = Vehicle.objects.select_for_update().get(pk=booking.vehicle_id)

        if action == 'confirm':
            conflict = Booking.objects.filter(
                vehicle=vehicle,
                booking_status__in=[Booking.BOOK_CONFIRMED, Booking.BOOK_COMPLETED],
            ).exclude(pk=booking.pk).exists()
            if conflict:
                messages.error(request, f'Another active confirmed booking already exists for {vehicle.model_name}.')
                return redirect('admin_panel:bookings')
            booking.booking_status = Booking.BOOK_CONFIRMED
            booking.payment_status = Booking.PAY_SUCCESS
            booking.save()
            old_s = vehicle.status
            vehicle.status = Vehicle.STATUS_RESERVED
            vehicle.save()
            VehicleStatusLog.objects.create(vehicle=vehicle, old_status=old_s, new_status=Vehicle.STATUS_RESERVED, changed_by=request.user, note=f'Confirmed {booking.booking_code}')
            _log_activity(request.user, 'Booking Confirmed', f'{booking.booking_code} confirmed for {vehicle.full_name}.')
            messages.success(request, f'{booking.booking_code} confirmed and vehicle marked Reserved.')

        elif action == 'complete':
            booking.booking_status = Booking.BOOK_COMPLETED
            booking.payment_status = Booking.PAY_SUCCESS
            booking.save()
            old_s = vehicle.status
            vehicle.status = Vehicle.STATUS_SOLD
            vehicle.save()
            VehicleStatusLog.objects.create(vehicle=vehicle, old_status=old_s, new_status=Vehicle.STATUS_SOLD, changed_by=request.user, note=f'Completed {booking.booking_code}')
            if not Sale.objects.filter(vehicle=vehicle).exists():
                Sale.objects.create(
                    vehicle=vehicle,
                    booking=booking,
                    buyer=booking.customer,
                    seller_dealer=vehicle.dealer.business_name if vehicle.dealer else (vehicle.seller_name or 'VELOCITY MOTORS'),
                    sale_price=vehicle.selling_price,
                    booking_date=booking.booking_date,
                    completion_date=timezone.now(),
                    status=Sale.STATUS_COMPLETED,
                )
            _log_activity(request.user, 'Sale Completed', f'{vehicle.full_name} sold via {booking.booking_code}.')
            messages.success(request, f'{booking.booking_code} completed and recorded as Sale.')

        elif action == 'cancel':
            booking.booking_status = Booking.BOOK_CANCELLED
            booking.save()
            if vehicle.status == Vehicle.STATUS_RESERVED:
                vehicle.status = Vehicle.STATUS_AVAILABLE
                vehicle.save()
            _log_activity(request.user, 'Booking Cancelled', f'{booking.booking_code} cancelled.')
            messages.info(request, f'{booking.booking_code} cancelled.')

        elif action == 'verify_payment':
            booking.payment_status = Booking.PAY_SUCCESS
            booking.save()
            Payment.objects.filter(booking=booking).update(status=Payment.STATUS_SUCCESS)
            messages.success(request, f'Payment verified for {booking.booking_code}.')

    return redirect('admin_panel:bookings')


@admin_required
def booking_receipt_view(request, pk):
    booking = get_object_or_404(Booking.objects.select_related('customer', 'vehicle', 'vehicle__brand'), pk=pk)
    payment = booking.payments.first()
    return render(request, 'admin_panel/booking_receipt.html', {
        'page_title': f'Receipt {booking.booking_code}',
        'booking': booking,
        'payment': payment,
    })


@admin_required
def payment_list_view(request):
    status = request.GET.get('status', '').strip()
    q = request.GET.get('q', '').strip()
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()

    qs = Payment.objects.select_related('booking', 'customer', 'booking__vehicle', 'booking__vehicle__brand')
    if status:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(booking__booking_code__icontains=q)
            | Q(customer__email__icontains=q)
            | Q(customer__first_name__icontains=q)
            | Q(customer__last_name__icontains=q)
            | Q(cashfree_order_id__icontains=q)
            | Q(cashfree_payment_id__icontains=q)
            | Q(transaction_id__icontains=q)
        )
    if date_from:
        qs = qs.filter(payment_date__date__gte=date_from)
    if date_to:
        qs = qs.filter(payment_date__date__lte=date_to)

    return render(request, 'admin_panel/payments.html', {
        'page_title': 'Payment Management',
        'payments': qs,
        'status_filter': status,
        'q': q,
        'date_from': date_from,
        'date_to': date_to,
        'status_choices': [c[0] for c in Payment.STATUS_CHOICES],
    })


@admin_required
def payment_detail_view(request, pk):
    payment = get_object_or_404(
        Payment.objects.select_related('booking', 'customer', 'customer__customer_profile', 'booking__vehicle', 'booking__vehicle__brand'),
        pk=pk,
    )
    return render(request, 'admin_panel/payment_detail.html', {
        'page_title': f'Payment {payment.transaction_id}',
        'payment': payment,
    })


@admin_required
@require_POST
def payment_action_view(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    action = request.POST.get('action', '')
    if action == 'verify':
        # Never allow admins to falsely convert Failed/Cancelled payments into Successful
        if payment.status != Payment.STATUS_PENDING:
            messages.error(request, f'Only Pending payments can be verified (current status: {payment.status}).')
            return redirect('admin_panel:payments')
        payment.status = Payment.STATUS_SUCCESS
        payment.payment_verified = True
        payment.save(update_fields=['status', 'payment_verified', 'updated_at'])
        payment.booking.payment_status = Booking.PAY_SUCCESS
        payment.booking.save(update_fields=['payment_status'])
        _log_activity(request.user, 'Payment Verified', f'Verified payment {payment.transaction_id}.')
        messages.success(request, f'Transaction {payment.transaction_id} marked Successful.')
    elif action == 'refund':
        if payment.status != Payment.STATUS_SUCCESS:
            messages.error(request, 'Only successful payments are eligible for refund.')
            return redirect('admin_panel:payments')
        payment.status = Payment.STATUS_REFUNDED
        payment.refund_reason = request.POST.get('reason', 'Admin approved refund').strip()
        payment.save()
        payment.booking.payment_status = Booking.PAY_REFUNDED
        payment.booking.booking_status = Booking.BOOK_REFUNDED
        payment.booking.save()
        _log_activity(request.user, 'Payment Refunded', f'Refunded {payment.transaction_id}.')
        messages.success(request, f'Transaction {payment.transaction_id} refunded.')
    return redirect(request.META.get('HTTP_REFERER', '/admin-panel/payments/'))


@admin_required
def refund_list_view(request):
    refunds = Payment.objects.filter(status=Payment.STATUS_REFUNDED).select_related('booking', 'customer')
    eligible = Payment.objects.filter(status=Payment.STATUS_SUCCESS).select_related('booking', 'customer')[:20]
    return render(request, 'admin_panel/refunds.html', {
        'page_title': 'Refund Requests & History',
        'refunds': refunds,
        'eligible': eligible,
    })


@admin_required
def sales_list_view(request):
    completed_qs = Sale.objects.filter(status=Sale.STATUS_COMPLETED).select_related('vehicle', 'vehicle__brand', 'buyer')
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    stats = {
        'total_sales': completed_qs.count(),
        'monthly_sales': completed_qs.filter(completion_date__gte=month_start).count(),
        'total_revenue': completed_qs.aggregate(s=Sum('sale_price'))['s'] or 0,
        'avg_price': completed_qs.aggregate(a=Avg('sale_price'))['a'] or 0,
    }
    return render(request, 'admin_panel/sales.html', {
        'page_title': 'Sales Management',
        'sales': Sale.objects.select_related('vehicle', 'vehicle__brand', 'buyer').all(),
        'stats': stats,
    })


# ==================== ENQUIRIES, TEST DRIVES, REVIEWS, NOTIFICATIONS ====================

@admin_required
def enquiry_list_view(request):
    status = request.GET.get('status', '')
    qs = Enquiry.objects.select_related('vehicle', 'dealer')
    if status:
        qs = qs.filter(status=status)
    return render(request, 'admin_panel/enquiries.html', {
        'page_title': 'Customer Enquiries',
        'enquiries': qs,
        'dealers': DealerProfile.objects.filter(verification_status=DealerProfile.STATUS_VERIFIED),
        'status_filter': status,
    })


@admin_required
@require_POST
def enquiry_action_view(request, pk):
    enq = get_object_or_404(Enquiry, pk=pk)
    if request.POST.get('reply_message'):
        enq.reply_message = request.POST['reply_message'].strip()
        enq.status = Enquiry.STATUS_RESPONDED
    if request.POST.get('status'):
        enq.status = request.POST['status']
    if request.POST.get('dealer_id'):
        enq.dealer = DealerProfile.objects.filter(pk=request.POST['dealer_id']).first()
    enq.save()
    _log_activity(request.user, 'Enquiry Updated', f'{enq.enquiry_code} -> {enq.status}.')
    messages.success(request, f'Enquiry {enq.enquiry_code} updated.')
    return redirect('admin_panel:enquiries')


@admin_required
def test_drive_list_view(request):
    qs = TestDriveRequest.objects.select_related('vehicle', 'vehicle__brand', 'dealer')
    return render(request, 'admin_panel/test_drives.html', {
        'page_title': 'Test Drive Requests',
        'requests': qs,
        'dealers': DealerProfile.objects.filter(verification_status=DealerProfile.STATUS_VERIFIED),
    })


@admin_required
@require_POST
def test_drive_action_view(request, pk):
    td = get_object_or_404(TestDriveRequest, pk=pk)
    if request.POST.get('status'):
        td.status = request.POST['status']
    if request.POST.get('preferred_date'):
        td.preferred_date = request.POST['preferred_date']
    if request.POST.get('dealer_id'):
        td.dealer = DealerProfile.objects.filter(pk=request.POST['dealer_id']).first()
    td.save()
    _log_activity(request.user, 'Test Drive Updated', f'{td.request_code} -> {td.status}.')
    messages.success(request, f'Test drive {td.request_code} updated ({td.status}).')
    return redirect('admin_panel:test_drives')


@admin_required
def review_list_view(request):
    reviews = Review.objects.select_related('vehicle', 'vehicle__brand', 'customer')
    return render(request, 'admin_panel/reviews.html', {
        'page_title': 'Reviews & Ratings',
        'reviews': reviews,
    })


@admin_required
@require_POST
def review_action_view(request, pk):
    rev = get_object_or_404(Review, pk=pk)
    status = request.POST.get('status', '')
    if status in {c[0] for c in Review.STATUS_CHOICES}:
        rev.status = status
        rev.save()
        messages.success(request, f'Review #{rev.pk} marked {status}.')
    return redirect('admin_panel:reviews')


@admin_required
def notification_list_view(request):
    if request.method == 'POST':
        if request.POST.get('mark_all'):
            Notification.objects.filter(is_read=False).update(is_read=True)
            messages.success(request, 'All notifications marked as read.')
        elif request.POST.get('notif_id'):
            Notification.objects.filter(pk=request.POST['notif_id']).update(is_read=True)
        return redirect('admin_panel:notifications')

    return render(request, 'admin_panel/notifications.html', {
        'page_title': 'Notifications Centre',
        'notifications': Notification.objects.all(),
    })


# ==================== REPORTS, CSV EXPORTS, ADMIN PROFILE & SETTINGS ====================

@admin_required
def reports_view(request):
    report_type = request.GET.get('type', 'sales')
    range_key = request.GET.get('range', '6m')
    start_str = request.GET.get('start', '')
    end_str = request.GET.get('end', '')

    brand_sales = VehicleBrand.objects.annotate(
        sold_count=Count('vehicles', filter=Q(vehicles__status=Vehicle.STATUS_SOLD)),
        total_count=Count('vehicles'),
    ).order_by('-sold_count', '-total_count')

    dealer_perf = DealerProfile.objects.annotate(
        listings=Count('vehicles', distinct=True),
        sold=Count('vehicles', filter=Q(vehicles__status=Vehicle.STATUS_SOLD), distinct=True),
        enq_count=Count('enquiries', distinct=True),
    )

    return render(request, 'admin_panel/reports.html', {
        'page_title': 'Reports & Exports',
        'report_type': report_type,
        'range_key': range_key,
        'start_str': start_str,
        'end_str': end_str,
        'chart_data': _build_chart_payload(range_key, start_str, end_str),
        'brand_sales': brand_sales,
        'dealer_perf': dealer_perf,
        'sales': Sale.objects.filter(status=Sale.STATUS_COMPLETED).select_related('vehicle', 'buyer'),
        'bookings': Booking.objects.select_related('customer', 'vehicle')[:30],
        'payments': Payment.objects.select_related('booking', 'customer')[:30],
    })


@admin_required
def export_report_csv(request):
    report_type = request.GET.get('type', 'sales')
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="velocity_motors_{report_type}_report.csv"'
    writer = csv.writer(response)

    if report_type == 'inventory':
        writer.writerow(['ID', 'Brand', 'Model', 'Year', 'Fuel', 'Transmission', 'Price (INR)', 'Status', 'Location'])
        for v in Vehicle.objects.select_related('brand'):
            writer.writerow([v.pk, v.brand.name, v.model_name, v.manufacturing_year, v.fuel_type, v.transmission, v.selling_price, v.status, v.location])
    elif report_type == 'bookings':
        writer.writerow(['Booking Code', 'Customer', 'Vehicle', 'Amount (INR)', 'Payment Status', 'Booking Status', 'Date'])
        for b in Booking.objects.select_related('customer', 'vehicle'):
            writer.writerow([b.booking_code, b.customer.email, b.vehicle.full_name, b.booking_amount, b.payment_status, b.booking_status, b.booking_date])
    elif report_type == 'payments':
        writer.writerow(['Transaction ID', 'Booking Code', 'Customer', 'Vehicle', 'Amount (INR)', 'Method', 'Cashfree Order ID', 'Cashfree Payment ID', 'Verified', 'Status', 'Date'])
        for p in Payment.objects.select_related('booking', 'customer', 'booking__vehicle'):
            writer.writerow([p.transaction_id, p.booking.booking_code, p.customer.email, p.booking.vehicle.full_name, p.amount, p.payment_method, p.cashfree_order_id, p.cashfree_payment_id, p.payment_verified, p.status, p.payment_date])
    elif report_type == 'customers':
        writer.writerow(['ID', 'Username', 'Name', 'Email', 'Joined', 'Active'])
        for u in User.objects.filter(is_staff=False, is_superuser=False):
            writer.writerow([u.pk, u.username, u.get_full_name(), u.email, u.date_joined, u.is_active])
    else:
        writer.writerow(['Sale Code', 'Vehicle', 'Buyer', 'Dealer/Seller', 'Sale Price (INR)', 'Completion Date', 'Status'])
        for s in Sale.objects.select_related('vehicle', 'buyer'):
            writer.writerow([s.sale_code, s.vehicle.full_name, s.buyer.email if s.buyer else '', s.seller_dealer, s.sale_price, s.completion_date, s.status])

    return response


@admin_required
def admin_profile_view(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form_type = request.POST.get('form_type', 'profile')
        if form_type == 'password':
            curr = request.POST.get('current_password', '')
            new1 = request.POST.get('new_password', '')
            new2 = request.POST.get('confirm_password', '')
            if not request.user.check_password(curr):
                messages.error(request, 'Current password is incorrect.')
            elif len(new1) < 8 or new1 != new2:
                messages.error(request, 'New passwords must match and be at least 8 characters.')
            else:
                request.user.set_password(new1)
                request.user.save()
                update_session_auth_hash(request, request.user)
                _log_activity(request.user, 'Password Changed', 'Administrator updated password.')
                messages.success(request, 'Password updated securely.')
        else:
            request.user.first_name = request.POST.get('first_name', '').strip()
            request.user.last_name = request.POST.get('last_name', '').strip()
            request.user.email = request.POST.get('email', request.user.email).strip()
            request.user.save()
            profile.phone = request.POST.get('phone', '').strip()
            if request.FILES.get('profile_image'):
                profile.profile_image = request.FILES['profile_image']
            profile.save()
            messages.success(request, 'Administrator profile saved.')
        return redirect('admin_panel:profile')

    return render(request, 'admin_panel/profile.html', {
        'page_title': 'Administrator Profile',
        'profile': profile,
    })


@admin_required
def website_settings_view(request):
    settings_obj, _ = WebsiteSetting.objects.get_or_create(pk=1)
    if request.method == 'POST':
        settings_obj.site_name = request.POST.get('site_name', settings_obj.site_name).strip()
        settings_obj.tagline = request.POST.get('tagline', settings_obj.tagline).strip()
        settings_obj.contact_email = request.POST.get('contact_email', settings_obj.contact_email).strip()
        settings_obj.contact_phone = request.POST.get('contact_phone', settings_obj.contact_phone).strip()
        settings_obj.business_address = request.POST.get('business_address', settings_obj.business_address).strip()
        settings_obj.instagram_url = request.POST.get('instagram_url', '').strip()
        settings_obj.youtube_url = request.POST.get('youtube_url', '').strip()
        settings_obj.linkedin_url = request.POST.get('linkedin_url', '').strip()
        if request.FILES.get('logo'):
            settings_obj.logo = request.FILES['logo']
        settings_obj.save()
        _log_activity(request.user, 'Website Settings Updated', 'Updated global showroom configuration.')
        messages.success(request, 'Website settings saved.')
        return redirect('admin_panel:settings')

    return render(request, 'admin_panel/settings.html', {
        'page_title': 'Website Settings',
        'settings_obj': settings_obj,
    })
