import base64
import hashlib
import hmac
import json
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import (
    Booking,
    DealerProfile,
    Notification,
    Payment,
    Sale,
    Vehicle,
    VehicleBrand,
    VehicleCategory,
)


class AdminDashboardTestSuite(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            email='admin@velocitymotors.in',
            password='Admin@TestPassword1',
        )
        self.customer = User.objects.create_user(
            username='cust_test',
            email='cust@example.com',
            password='User@TestPassword1',
            is_staff=False,
        )
        self.brand = VehicleBrand.objects.create(name='Porsche', code='POR')
        self.category = VehicleCategory.objects.create(name='Sports Cars', description='Track icons')
        self.dealer = DealerProfile.objects.create(
            dealer_name='Test Dealer',
            business_name='Velocity Worli',
            email='dealer@velocitymotors.in',
            phone='+91 98200 11223',
            location='Mumbai',
            verification_status=DealerProfile.STATUS_VERIFIED,
        )
        self.vehicle = Vehicle.objects.create(
            brand=self.brand,
            category=self.category,
            model_name='911 Carrera',
            manufacturing_year=2024,
            selling_price=Decimal('19900000.00'),
            dealer=self.dealer,
            status=Vehicle.STATUS_PENDING,
        )

    def test_admin_routes_require_staff_auth(self):
        resp = self.client.get('/admin-panel/')
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/admin-panel/login/', resp.url)

        self.client.login(username='cust_test', password='User@TestPassword1')
        resp_cust = self.client.get('/admin-panel/')
        self.assertEqual(resp_cust.status_code, 302)
        self.assertIn('/admin-panel/login/', resp_cust.url)

    def test_admin_login_by_email_and_all_pages_render(self):
        resp = self.client.post('/admin-panel/login/', {
            'username': 'admin@velocitymotors.in',
            'password': 'Admin@TestPassword1',
            'remember_me': 'on',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, '/admin-panel/')

        routes = [
            'overview', 'analytics', 'vehicles', 'vehicle_add', 'pending_approvals',
            'brands', 'categories', 'customers', 'dealers', 'sellers', 'admin_users',
            'bookings', 'payments', 'sales', 'refunds', 'enquiries', 'test_drives',
            'reviews', 'notifications', 'reports', 'profile', 'settings',
        ]
        for rname in routes:
            r = self.client.get(reverse(f'admin_panel:{rname}'))
            self.assertEqual(r.status_code, 200, f'Route admin_panel:{rname} failed with {r.status_code}')

    def test_pending_vehicle_hidden_until_approved(self):
        pub_before = self.client.get('/api/vehicles/').json()['vehicles']
        self.assertEqual(len(pub_before), 0)

        self.client.force_login(self.admin_user)
        self.client.post(reverse('admin_panel:vehicle_status', args=[self.vehicle.pk]), {'status': 'Approved'})
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.status, Vehicle.STATUS_APPROVED)

        pub_after = self.client.get('/api/vehicles/').json()['vehicles']
        self.assertEqual(len(pub_after), 1)

    def test_brand_delete_blocked_when_vehicles_exist(self):
        self.client.force_login(self.admin_user)
        self.client.post(reverse('admin_panel:brand_delete', args=[self.brand.pk]))
        self.assertTrue(VehicleBrand.objects.filter(pk=self.brand.pk).exists())

    def test_booking_conflict_prevented_and_sale_completed(self):
        self.client.force_login(self.admin_user)
        self.vehicle.status = Vehicle.STATUS_AVAILABLE
        self.vehicle.save()

        b1 = Booking.objects.create(customer=self.customer, vehicle=self.vehicle, booking_amount=Decimal('100000'))
        b2 = Booking.objects.create(customer=self.customer, vehicle=self.vehicle, booking_amount=Decimal('100000'))

        self.client.post(reverse('admin_panel:booking_action', args=[b1.pk]), {'action': 'confirm'})
        b1.refresh_from_db()
        self.assertEqual(b1.booking_status, Booking.BOOK_CONFIRMED)

        # Second active booking for same vehicle must be rejected
        self.client.post(reverse('admin_panel:booking_action', args=[b2.pk]), {'action': 'confirm'})
        b2.refresh_from_db()
        self.assertEqual(b2.booking_status, Booking.BOOK_PENDING)

        # Complete first booking -> creates Sale & marks Vehicle Sold
        self.client.post(reverse('admin_panel:booking_action', args=[b1.pk]), {'action': 'complete'})
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.status, Vehicle.STATUS_SOLD)
        self.assertTrue(Sale.objects.filter(vehicle=self.vehicle, status=Sale.STATUS_COMPLETED).exists())


@override_settings(
    CASHFREE_APP_ID='TEST_APP_ID_123',
    CASHFREE_SECRET_KEY='TEST_SECRET_KEY_ABC',
    CASHFREE_ENV='sandbox',
    CASHFREE_API_VERSION='2025-01-01',
)
class CashfreePaymentIntegrationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_superuser(
            username='cf_admin',
            email='cf_admin@velocitymotors.in',
            password='Admin@Password1',
        )
        self.customer = User.objects.create_user(
            username='cf_buyer1',
            email='cf_buyer1@example.com',
            password='Buyer@Password1',
        )
        self.other_user = User.objects.create_user(
            username='cf_buyer2',
            email='cf_buyer2@example.com',
            password='Buyer@Password2',
        )
        self.brand = VehicleBrand.objects.create(name='Porsche', code='POR')
        self.category = VehicleCategory.objects.create(name='Sports Cars', description='Track icons')
        self.vehicle = Vehicle.objects.create(
            brand=self.brand,
            category=self.category,
            model_name='911 Carrera',
            manufacturing_year=2024,
            selling_price=Decimal('19900000.00'),
            status=Vehicle.STATUS_AVAILABLE,
        )

    def test_unauthenticated_request_rejected(self):
        resp = self.client.post(
            '/api/payments/create-order/',
            data=json.dumps({'vehicle_id': self.vehicle.slug, 'plan_type': 'token', 'plan_value': 100000}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 401)

    @override_settings(CASHFREE_APP_ID='YOUR_SANDBOX_APP_ID', CASHFREE_SECRET_KEY='YOUR_SANDBOX_SECRET_KEY')
    def test_placeholder_credentials_return_503(self):
        self.client.force_login(self.customer)
        resp = self.client.post(
            '/api/payments/create-order/',
            data=json.dumps({'vehicle_id': self.vehicle.slug, 'plan_type': 'token', 'plan_value': 100000}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 503)

    @patch('showroom.views_payments.requests.get')
    @patch('showroom.views_payments.requests.post')
    def test_order_creation_verify_success_and_ownership(self, mock_post, mock_get):
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {'order_id': 'VM_CF_TEST_1', 'payment_session_id': 'session_cf_test_1'},
        )
        self.client.force_login(self.customer)

        # Tampered amount in body is ignored by backend
        resp = self.client.post(
            '/api/payments/create-order/',
            data=json.dumps({'vehicle_id': self.vehicle.slug, 'plan_type': 'token', 'plan_value': 100000, 'amount': 1}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['payment_session_id'], 'session_cf_test_1')
        self.assertEqual(data['amount'], 100000.0)
        self.assertNotIn('TEST_SECRET_KEY_ABC', json.dumps(data))

        # Duplicate submission reuses existing pending order
        dup = self.client.post(
            '/api/payments/create-order/',
            data=json.dumps({'vehicle_id': self.vehicle.slug, 'plan_type': 'token', 'plan_value': 100000}),
            content_type='application/json',
        )
        self.assertEqual(dup.json()['booking_id'], data['booking_id'])

        # Car not marked Sold on booking creation
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.status, Vehicle.STATUS_AVAILABLE)

        # Pending state returns Pending (no false success)
        mock_get.side_effect = [
            MagicMock(status_code=200, json=lambda: {'order_status': 'ACTIVE', 'order_amount': 100000}),
            MagicMock(status_code=200, json=lambda: []),
        ]
        pending_res = self.client.post(
            '/api/payments/verify/',
            data=json.dumps({'booking_id': data['booking_id'], 'order_id': 'VM_CF_TEST_1'}),
            content_type='application/json',
        )
        self.assertEqual(pending_res.status_code, 200)
        self.assertFalse(pending_res.json()['verified'])
        self.assertEqual(pending_res.json()['state'], 'PENDING')

        # Verified UPI/Card/NetBanking/Wallet success
        mock_get.side_effect = [
            MagicMock(status_code=200, json=lambda: {'order_status': 'PAID', 'order_amount': 100000}),
            MagicMock(status_code=200, json=lambda: [{
                'cf_payment_id': 'cf_pay_999',
                'payment_status': 'SUCCESS',
                'payment_amount': 100000,
                'payment_method': {'upi': {'upi_id': 'test@upi'}},
            }]),
        ]
        ok_res = self.client.post(
            '/api/payments/verify/',
            data=json.dumps({'booking_id': data['booking_id'], 'order_id': 'VM_CF_TEST_1'}),
            content_type='application/json',
        )
        self.assertEqual(ok_res.status_code, 200)
        self.assertTrue(ok_res.json()['verified'])
        self.assertEqual(ok_res.json()['payment_method'], 'Cashfree (UPI)')

        # Other customer cannot view status
        self.client.force_login(self.other_user)
        forbidden = self.client.get(f"/api/payments/status/{data['booking_id']}/")
        self.assertEqual(forbidden.status_code, 403)

    @patch('showroom.views_payments.requests.get')
    @patch('showroom.views_payments.requests.post')
    def test_failed_cancelled_and_amount_mismatch(self, mock_post, mock_get):
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {'order_id': 'VM_CF_FAIL_1', 'payment_session_id': 'session_fail_1'},
        )
        self.client.force_login(self.customer)
        order = self.client.post(
            '/api/payments/create-order/',
            data=json.dumps({'vehicle_id': self.vehicle.slug, 'plan_type': 'token', 'plan_value': 50000}),
            content_type='application/json',
        ).json()

        # Incorrect payment amount rejected
        mock_get.side_effect = [
            MagicMock(status_code=200, json=lambda: {'order_status': 'PAID', 'order_amount': 500}),
            MagicMock(status_code=200, json=lambda: [{'cf_payment_id': 'cf_bad', 'payment_status': 'SUCCESS', 'payment_amount': 500}]),
        ]
        bad_amt = self.client.post(
            '/api/payments/verify/',
            data=json.dumps({'booking_id': order['booking_id'], 'order_id': 'VM_CF_FAIL_1'}),
            content_type='application/json',
        )
        self.assertEqual(bad_amt.status_code, 400)
        self.assertFalse(bad_amt.json()['verified'])

        # Admin cannot falsely convert Failed payment into Successful
        p = Payment.objects.get(cashfree_order_id='VM_CF_FAIL_1')
        self.assertEqual(p.status, Payment.STATUS_FAILED)
        self.client.force_login(self.admin_user)
        self.client.post(reverse('admin_panel:payment_action', args=[p.pk]), {'action': 'verify'})
        p.refresh_from_db()
        self.assertEqual(p.status, Payment.STATUS_FAILED)

    @patch('showroom.views_payments.requests.get')
    @patch('showroom.views_payments.requests.post')
    def test_two_customers_full_purchase_no_duplicate_sale(self, mock_post, mock_get):
        mock_post.side_effect = [
            MagicMock(status_code=200, json=lambda: {'order_id': 'VM_CF_FULL_1', 'payment_session_id': 'sess_1'}),
            MagicMock(status_code=200, json=lambda: {'order_id': 'VM_CF_FULL_2', 'payment_session_id': 'sess_2'}),
        ]
        self.client.force_login(self.customer)
        o1 = self.client.post(
            '/api/payments/create-order/',
            data=json.dumps({'vehicle_id': self.vehicle.slug, 'plan_type': 'full'}),
            content_type='application/json',
        ).json()

        self.client.force_login(self.other_user)
        o2 = self.client.post(
            '/api/payments/create-order/',
            data=json.dumps({'vehicle_id': self.vehicle.slug, 'plan_type': 'full'}),
            content_type='application/json',
        ).json()

        # First customer completes purchase
        self.client.force_login(self.customer)
        mock_get.side_effect = [
            MagicMock(status_code=200, json=lambda: {'order_status': 'PAID', 'order_amount': 19900000}),
            MagicMock(status_code=200, json=lambda: [{'cf_payment_id': 'cf_f1', 'payment_status': 'SUCCESS', 'payment_amount': 19900000, 'payment_method': {'netbanking': {}}}]),
        ]
        r1 = self.client.post('/api/payments/verify/', data=json.dumps({'booking_id': o1['booking_id'], 'order_id': 'VM_CF_FULL_1'}), content_type='application/json')
        self.assertEqual(r1.status_code, 200)
        self.assertTrue(r1.json()['verified'])

        # Second customer's verification must NOT create a duplicate sale
        self.client.force_login(self.other_user)
        mock_get.side_effect = [
            MagicMock(status_code=200, json=lambda: {'order_status': 'PAID', 'order_amount': 19900000}),
            MagicMock(status_code=200, json=lambda: [{'cf_payment_id': 'cf_f2', 'payment_status': 'SUCCESS', 'payment_amount': 19900000, 'payment_method': {'card': {}}}]),
        ]
        r2 = self.client.post('/api/payments/verify/', data=json.dumps({'booking_id': o2['booking_id'], 'order_id': 'VM_CF_FULL_2'}), content_type='application/json')
        self.assertEqual(r2.status_code, 400)
        self.assertEqual(Sale.objects.filter(vehicle=self.vehicle).count(), 1)

    @patch('showroom.views_payments.requests.post')
    def test_cashfree_webhook_signature_and_idempotency(self, mock_post):
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {'order_id': 'VM_CF_WH_1', 'payment_session_id': 'sess_wh_1'},
        )
        self.client.force_login(self.customer)
        self.client.post(
            '/api/payments/create-order/',
            data=json.dumps({'vehicle_id': self.vehicle.slug, 'plan_type': 'downpayment', 'plan_value': 20}),
            content_type='application/json',
        )

        raw_body = json.dumps({
            'type': 'PAYMENT_SUCCESS_WEBHOOK',
            'event_time': '2026-12-11T14:50:00+05:30',
            'data': {
                'order': {'order_id': 'VM_CF_WH_1', 'order_amount': 3980000},
                'payment': {'cf_payment_id': 'cf_wh_pay_1', 'payment_status': 'SUCCESS', 'payment_amount': 3980000, 'payment_method': {'wallet': {}}},
            },
        }).encode('utf-8')
        ts = '1765444800'
        sig = base64.b64encode(hmac.new(b'TEST_SECRET_KEY_ABC', ts.encode('utf-8') + raw_body, hashlib.sha256).digest()).decode('utf-8')

        bad = self.client.post('/api/payments/webhook/', data=raw_body, content_type='application/json', HTTP_X_WEBHOOK_SIGNATURE='bad', HTTP_X_WEBHOOK_TIMESTAMP=ts)
        self.assertEqual(bad.status_code, 400)

        ok = self.client.post('/api/payments/webhook/', data=raw_body, content_type='application/json', HTTP_X_WEBHOOK_SIGNATURE=sig, HTTP_X_WEBHOOK_TIMESTAMP=ts, HTTP_X_IDEMPOTENCY_KEY='cf_evt_1')
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()['status'], 'ok')

        dup = self.client.post('/api/payments/webhook/', data=raw_body, content_type='application/json', HTTP_X_WEBHOOK_SIGNATURE=sig, HTTP_X_WEBHOOK_TIMESTAMP=ts, HTTP_X_IDEMPOTENCY_KEY='cf_evt_1')
        self.assertEqual(dup.status_code, 200)
        self.assertEqual(dup.json()['status'], 'already_processed')
