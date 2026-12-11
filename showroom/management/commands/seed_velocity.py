from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from showroom.models import (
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
    VehicleCategory,
    WebsiteSetting,
)


class Command(BaseCommand):
    help = 'Seed VELOCITY MOTORS MySQL database with initial showroom records when empty.'

    def handle(self, *args, **options):
        now = timezone.now()

        # 1. Admin & Demo Customers
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@velocitymotors.in',
                'first_name': 'Showroom',
                'last_name': 'Administrator',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('Admin@2026')
            admin_user.save()
        CustomerProfile.objects.get_or_create(user=admin_user, defaults={'phone': '+91 22 4900 8800', 'city': 'Mumbai'})

        demo_customers = [
            ('aarav', 'client@velocitymotors.in', 'Aarav', 'Singhania', '+91 98200 11223', 'Mumbai'),
            ('rhea', 'rhea.kapoor@example.com', 'Rhea', 'Kapoor', '+91 98111 22334', 'New Delhi'),
            ('vikram', 'vikram.mehta@example.com', 'Vikramaditya', 'Mehta', '+91 98450 33445', 'Bengaluru'),
            ('kabir', 'kabir.oberoi@example.com', 'Kabir', 'Oberoi', '+91 98330 44556', 'Mumbai'),
            ('ananya', 'ananya.deshmukh@example.com', 'Ananya', 'Deshmukh', '+91 98220 55667', 'Pune'),
        ]
        cust_objs = []
        for uname, email, fn, ln, phone, city in demo_customers:
            u, c = User.objects.get_or_create(
                username=uname,
                defaults={'email': email, 'first_name': fn, 'last_name': ln, 'is_staff': False},
            )
            if c:
                u.set_password('Velocity@2026')
                u.save()
            CustomerProfile.objects.get_or_create(user=u, defaults={'phone': phone, 'city': city})
            cust_objs.append(u)

        if Vehicle.objects.exists():
            self._sync_60_showroom_vehicles(now)
            self.stdout.write(self.style.SUCCESS('Synced all 60 showroom vehicles into MySQL!'))
            WebsiteSetting.objects.get_or_create(pk=1)
            return

        # 2. Website Settings
        WebsiteSetting.objects.get_or_create(pk=1)

        # 3. Brands & Categories
        brands_data = [
            ('Porsche', 'POR'), ('BMW', 'BMW'), ('Mercedes-Benz', 'MB'), ('Audi', 'AUDI'),
            ('Lamborghini', 'LAM'), ('Ferrari', 'FER'), ('Land Rover', 'LR'), ('Jaguar', 'JAG'),
            ('Volvo', 'VOL'), ('Lexus', 'LEX'), ('Toyota', 'TOY'), ('Mahindra', 'MAH'),
        ]
        brands = {}
        for name, code in brands_data:
            brands[name], _ = VehicleBrand.objects.get_or_create(name=name, defaults={'code': code})

        cats_data = [
            ('SUVs', 'Commanding presence & all-terrain composure'),
            ('Sedans', 'Executive poise and whisper-quiet refinement'),
            ('Hatchbacks', 'Compact agility with sharp performance DNA'),
            ('Sports Cars', 'Pure track-bred dynamics and visceral sound'),
            ('Coupes', 'Sculpted fastback silhouettes built to thrill'),
            ('Convertibles', 'Open-sky grand touring without compromise'),
            ('Electric Vehicle', 'Instant silent torque with zero tailpipe emissions'),
            ('MUV', 'Spacious luxury multi-utility tourers'),
        ]
        cats = {}
        for name, desc in cats_data:
            cats[name], _ = VehicleCategory.objects.get_or_create(name=name, defaults={'description': desc})

        # 4. Dealers
        dealers_data = [
            ('Siddharth Malhotra', 'Velocity Worli Flagship', 'worli@velocitymotors.in', '+91 22 4900 8801', 'Mumbai', DealerProfile.STATUS_VERIFIED),
            ('Devika Rathore', 'Capital Exotics Chanakyapuri', 'delhi@velocitymotors.in', '+91 11 4900 7701', 'New Delhi', DealerProfile.STATUS_VERIFIED),
            ('Rohan Kulkarni', 'Lavelle Prestige Motors', 'blr@velocitymotors.in', '+91 80 4900 6601', 'Bengaluru', DealerProfile.STATUS_VERIFIED),
            ('Arjun Reddy', 'Jubilee Bespoke Auto', 'hyd@velocitymotors.in', '+91 40 4900 5501', 'Hyderabad', DealerProfile.STATUS_PENDING),
        ]
        dealers = []
        for dn, bn, em, ph, loc, st in dealers_data:
            d, _ = DealerProfile.objects.get_or_create(
                email=em,
                defaults={'dealer_name': dn, 'business_name': bn, 'phone': ph, 'location': loc, 'verification_status': st},
            )
            dealers.append(d)

        # 5. Vehicles (across Available, Reserved, Sold, Pending Approval, Draft)
        vehicles_seed = [
            ('Porsche', 'Sports Cars', '911 Carrera', 'Coupe PDK', 2024, 'Petrol', 'Automatic', '2981 cc', 1250, 'Jet Black Metallic', 19900000, 'images/cars/porsche-911-carrera.jpg', Vehicle.STATUS_AVAILABLE, dealers[0], True, True, 160),
            ('BMW', 'Coupes', 'M4 Competition', 'xDrive Carbon', 2024, 'Petrol', 'Automatic', '2993 cc', 2100, 'Black Sapphire', 14800000, 'images/cars/bmw-m4-competition.jpg', Vehicle.STATUS_AVAILABLE, dealers[1], True, True, 145),
            ('Mercedes-Benz', 'Sports Cars', 'AMG GT', 'Biturbo V8', 2023, 'Petrol', 'Automatic', '3982 cc', 3400, 'Obsidian Black', 27100000, 'images/cars/mercedes-amg-gt.jpg', Vehicle.STATUS_RESERVED, dealers[0], True, True, 130),
            ('Audi', 'Coupes', 'RS5', 'quattro Sport', 2024, 'Petrol', 'Automatic', '2894 cc', 1800, 'Mythos Black', 11300000, 'images/cars/audi-rs5.jpg', Vehicle.STATUS_AVAILABLE, dealers[2], True, False, 110),
            ('Lamborghini', 'Sports Cars', 'Huracan Tecnica', 'V10 LP 640-2', 2024, 'Petrol', 'Automatic', '5204 cc', 680, 'Nero Noctis', 44500000, 'images/cars/lamborghini-huracan.jpg', Vehicle.STATUS_SOLD, dealers[0], False, True, 155),
            ('Ferrari', 'Coupes', 'Roma V8', 'F1 DCT', 2023, 'Petrol', 'Automatic', '3855 cc', 1450, 'Grigio Titanio', 39500000, 'images/cars/ferrari-roma.jpg', Vehicle.STATUS_SOLD, dealers[1], False, True, 120),
            ('Land Rover', 'SUVs', 'Range Rover Autobiography', 'LWB Mild-Hybrid', 2024, 'Hybrid', 'Automatic', '2996 cc', 2900, 'Santorini Black', 28500000, 'images/categories/cat-suv.jpg', Vehicle.STATUS_AVAILABLE, dealers[0], False, True, 95),
            ('Mercedes-Benz', 'Sedans', 'S 580 4MATIC', 'Executive LWB', 2024, 'Hybrid', 'Automatic', '3982 cc', 3100, 'Obsidian Black', 18900000, 'images/categories/cat-sedan.jpg', Vehicle.STATUS_SOLD, dealers[2], False, True, 90),
            ('Porsche', 'Convertibles', '911 Carrera S Cabriolet', 'PDK', 2023, 'Petrol', 'Automatic', '2981 cc', 2650, 'Gentian Blue', 23400000, 'images/categories/cat-convertible.jpg', Vehicle.STATUS_AVAILABLE, dealers[0], False, True, 65),
            ('Audi', 'Hatchbacks', 'RS3 Performance Hatch', 'quattro', 2024, 'Petrol', 'Automatic', '2480 cc', 1950, 'Mythos Black', 8400000, 'images/categories/cat-hatchback.jpg', Vehicle.STATUS_AVAILABLE, dealers[1], False, False, 50),
            ('Porsche', 'Electric Vehicle', 'Taycan Turbo S', '800V Dual Motor', 2024, 'Electric', 'Automatic', 'Electric', 1600, 'Volcano Grey', 24400000, 'images/cars/porsche-taycan.jpg', Vehicle.STATUS_SOLD, dealers[1], False, True, 75),
            ('BMW', 'SUVs', 'X5 M Competition', 'V8 Hybrid', 2024, 'Hybrid', 'Automatic', '4395 cc', 2400, 'Carbon Black', 19200000, 'images/cars/bmw-x5m.jpg', Vehicle.STATUS_SOLD, dealers[2], False, True, 38),
            ('Mercedes-Benz', 'SUVs', 'AMG G 63', 'Night Magno', 2024, 'Petrol', 'Automatic', '3982 cc', 1900, 'Night Black Magno', 36500000, 'images/cars/mercedes-g63.jpg', Vehicle.STATUS_RESERVED, dealers[0], False, True, 24),
            ('Toyota', 'MUV', 'Vellfire Executive Lounge', 'Self-Charging Hybrid', 2024, 'Hybrid', 'Automatic', '2487 cc', 1800, 'Black Mica', 12400000, 'images/cars/toyota-landcruiser.jpg', Vehicle.STATUS_AVAILABLE, dealers[2], False, True, 18),
            ('Jaguar', 'Coupes', 'F-TYPE R75 Coupe', 'Supercharged V8', 2024, 'Petrol', 'Automatic', '5000 cc', 1350, 'Santorini Black', 15800000, 'images/cars/jaguar-ftype.jpg', Vehicle.STATUS_PENDING, None, False, True, 6),
            ('Porsche', 'SUVs', 'Cayenne Turbo GT', 'Coupe V8', 2024, 'Petrol', 'Automatic', '3996 cc', 2200, 'Arctic Grey', 26500000, 'images/cars/porsche-cayenne.jpg', Vehicle.STATUS_PENDING, None, False, True, 3),
            ('Toyota', 'Coupes', 'GR Supra 3.0 RZ', '6-Speed Manual', 2024, 'Petrol', 'Manual', '2998 cc', 1400, 'Nocturnal Black', 9800000, 'images/cars/toyota-supra.jpg', Vehicle.STATUS_PENDING, None, False, False, 2),
            ('Volvo', 'SUVs', 'XC90 T8 Recharge', 'Plug-In Hybrid', 2024, 'Electric', 'Automatic', '1969 cc', 1400, 'Onyx Black', 10400000, 'images/categories/cat-suv.jpg', Vehicle.STATUS_DRAFT, dealers[2], False, False, 1),
        ]

        created_vehicles = []
        for idx, row in enumerate(vehicles_seed):
            b_name, c_name, model, var, yr, fuel, trans, eng, kms, col, price, img, st, dlr, feat, lux, days_ago = row
            v = Vehicle.objects.create(
                brand=brands[b_name],
                category=cats[c_name],
                model_name=model,
                variant=var,
                manufacturing_year=yr,
                registration_year=yr,
                fuel_type=fuel,
                transmission=trans,
                engine_capacity=eng,
                kilometres_driven=kms,
                color=col,
                selling_price=Decimal(price),
                static_image_path=img,
                dealer=dlr,
                seller_name='Private Consignor' if dlr is None else dlr.dealer_name,
                seller_email='client@velocitymotors.in' if dlr is None else dlr.email,
                seller_phone='+91 98200 11223',
                location=dlr.location if dlr else 'Mumbai',
                status=st,
                is_featured=feat,
                is_luxury=lux,
                description=f'{yr} {b_name} {model} {var} finished in {col} with full showroom inspection.',
            )
            Vehicle.objects.filter(pk=v.pk).update(created_at=now - timedelta(days=days_ago))
            created_vehicles.append(v)

        # 6. Bookings, Payments & Sales across last 6 months (real time-series)
        sold_vehicles = [v for v in created_vehicles if v.status == Vehicle.STATUS_SOLD]
        reserved_vehicles = [v for v in created_vehicles if v.status == Vehicle.STATUS_RESERVED]

        sale_offsets = [150, 118, 82, 46, 14]
        for idx, sv in enumerate(sold_vehicles):
            cust = cust_objs[idx % len(cust_objs)]
            days = sale_offsets[idx % len(sale_offsets)]
            bk = Booking.objects.create(
                customer=cust,
                vehicle=sv,
                dealer=sv.dealer,
                booking_type='Down Payment',
                booking_amount=Decimal('500000.00'),
                payment_status=Booking.PAY_SUCCESS,
                booking_status=Booking.BOOK_COMPLETED,
            )
            Booking.objects.filter(pk=bk.pk).update(booking_date=now - timedelta(days=days + 3))
            p = Payment.objects.create(
                transaction_id=f'pay_seed_{1000 + idx}',
                booking=bk,
                customer=cust,
                amount=Decimal('500000.00'),
                gateway_amount=Decimal('10000.00'),
                payment_method='Razorpay',
                razorpay_payment_id=f'pay_seed_{1000 + idx}',
                status=Payment.STATUS_SUCCESS,
            )
            Payment.objects.filter(pk=p.pk).update(payment_date=now - timedelta(days=days + 3))
            Sale.objects.create(
                vehicle=sv,
                booking=bk,
                buyer=cust,
                seller_dealer=sv.dealer.business_name if sv.dealer else 'VELOCITY MOTORS',
                sale_price=sv.selling_price,
                booking_date=now - timedelta(days=days + 3),
                completion_date=now - timedelta(days=days),
                status=Sale.STATUS_COMPLETED,
            )

        for idx, rv in enumerate(reserved_vehicles):
            cust = cust_objs[(idx + 1) % len(cust_objs)]
            bk = Booking.objects.create(
                customer=cust,
                vehicle=rv,
                dealer=rv.dealer,
                booking_type='Token Reservation',
                booking_amount=Decimal('100000.00'),
                payment_status=Booking.PAY_SUCCESS,
                booking_status=Booking.BOOK_CONFIRMED,
            )
            Payment.objects.create(
                transaction_id=f'pay_res_{2000 + idx}',
                booking=bk,
                customer=cust,
                amount=Decimal('100000.00'),
                gateway_amount=Decimal('10000.00'),
                payment_method='Razorpay',
                razorpay_payment_id=f'pay_res_{2000 + idx}',
                status=Payment.STATUS_SUCCESS,
            )

        # 7. Enquiries, Test Drives, Reviews, Notifications, ActivityLogs
        Enquiry.objects.create(
            customer_name='Aarav Singhania',
            email='client@velocitymotors.in',
            phone='+91 98200 11223',
            vehicle=created_vehicles[0],
            dealer=dealers[0],
            message='Requesting full service dossier and paint thickness report for the 911 Carrera.',
            status=Enquiry.STATUS_NEW,
        )
        Enquiry.objects.create(
            customer_name='Rhea Kapoor',
            email='rhea.kapoor@example.com',
            phone='+91 98111 22334',
            vehicle=created_vehicles[1],
            dealer=dealers[1],
            message='Interested in enclosed delivery to South Delhi.',
            status=Enquiry.STATUS_IN_PROGRESS,
        )

        TestDriveRequest.objects.create(
            customer=cust_objs[0],
            customer_name='Aarav Singhania',
            email='client@velocitymotors.in',
            phone='+91 98200 11223',
            vehicle=created_vehicles[0],
            dealer=dealers[0],
            preferred_date=(now + timedelta(days=2)).date(),
            preferred_time='04:30 PM',
            location='Worli Sea Face Gallery, Mumbai',
            status=TestDriveRequest.STATUS_PENDING,
        )
        TestDriveRequest.objects.create(
            customer=cust_objs[2],
            customer_name='Vikramaditya Mehta',
            email='vikram.mehta@example.com',
            phone='+91 98450 33445',
            vehicle=created_vehicles[6],
            dealer=dealers[2],
            preferred_date=(now + timedelta(days=4)).date(),
            preferred_time='11:30 AM',
            location='Lavelle Road Lounge, Bengaluru',
            status=TestDriveRequest.STATUS_APPROVED,
        )

        Review.objects.create(
            customer=cust_objs[0],
            customer_name='Aarav Singhania',
            vehicle=created_vehicles[4],
            rating=5,
            comment='Immaculate handover and verified documentation from Worli Flagship.',
            status=Review.STATUS_APPROVED,
        )
        Review.objects.create(
            customer=cust_objs[1],
            customer_name='Rhea Kapoor',
            vehicle=created_vehicles[5],
            rating=5,
            comment='Seamless concierge experience from deposit to doorstep delivery.',
            status=Review.STATUS_PENDING,
        )

        Notification.objects.create(title='3 Vehicles Awaiting Approval', message='Jaguar F-TYPE R75, Porsche Cayenne Turbo GT, and Toyota GR Supra require review.', category='Approvals')
        Notification.objects.create(title='New Dealer Registration', message='Jubilee Bespoke Auto (Hyderabad) submitted verification documents.', category='Dealers')
        Notification.objects.create(title='New Booking Received', message='Token reservation confirmed for Mercedes-Benz AMG GT.', category='Bookings')

        ActivityLog.objects.create(actor=admin_user, action_type='System Seeded', description='Initial showroom database records populated.')
        ActivityLog.objects.create(actor=cust_objs[0], action_type='Booking Received', description='Token reservation completed for Mercedes-Benz AMG GT.')
        ActivityLog.objects.create(actor=cust_objs[0], action_type='Vehicle Listed', description='Submitted Jaguar F-TYPE R75 Coupe for admin approval.')

        self._sync_60_showroom_vehicles(now, brands, cats, dealers)
        self.stdout.write(self.style.SUCCESS('Successfully seeded VELOCITY MOTORS database with all 60 showroom vehicles!'))

    def _sync_60_showroom_vehicles(self, now, existing_brands=None, existing_cats=None, existing_dealers=None):
        """Ensure all 60 customer showroom vehicles from static/js/data.js exist as Available in MySQL."""
        import os
        import re
        from django.conf import settings

        data_js = os.path.join(settings.BASE_DIR, 'static', 'js', 'data.js')
        if not os.path.exists(data_js):
            return

        with open(data_js, 'r', encoding='utf-8') as f:
            txt = f.read()

        pattern = re.compile(
            r"\[\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*(\d+),\s*([\d.]+),\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*\n\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*\n\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*\n\s*'([^']+)',\s*(true|false),\s*(true|false)"
        )
        matches = pattern.findall(txt)

        brands = existing_brands or {b.name: b for b in VehicleBrand.objects.all()}
        cats = existing_cats or {c.name: c for c in VehicleCategory.objects.all()}
        dealers = existing_dealers or list(DealerProfile.objects.filter(verification_status=DealerProfile.STATUS_VERIFIED))

        for idx, m in enumerate(matches):
            (
                slug, b_name, model, yr, price_cr, fuel, trans, body,
                img_path, badge, mileage_str, power, accel, top_spd,
                engine, drivetrain, ext_col, int_col, loc, is_lux, is_feat
            ) = m

            brand_obj = brands.get(b_name)
            if not brand_obj:
                brand_obj, _ = VehicleBrand.objects.get_or_create(name=b_name, defaults={'code': b_name[:3].upper()})
                brands[b_name] = brand_obj

            cat_obj = cats.get(body)
            if not cat_obj:
                cat_obj, _ = VehicleCategory.objects.get_or_create(name=body)
                cats[body] = cat_obj

            static_rel = img_path.replace('../static/', '').lstrip('/')
            kms_digits = re.sub(r'[^\d]', '', mileage_str)
            kms = int(kms_digits) if kms_digits else 1500
            price_inr = Decimal(str(round(float(price_cr) * 10000000)))

            # Match by slug first; if a seeded demo vehicle had the same brand+model as Sold/Reserved,
            # create/keep the Available showroom unit with its exact slug so all 60 appear in Available Vehicles.
            existing = Vehicle.objects.filter(slug=slug).first()
            if existing:
                changed = False
                if existing.status != Vehicle.STATUS_AVAILABLE:
                    existing.status = Vehicle.STATUS_AVAILABLE
                    changed = True
                if existing.static_image_path != static_rel:
                    existing.static_image_path = static_rel
                    changed = True
                if existing.is_luxury != (is_lux == 'true'):
                    existing.is_luxury = (is_lux == 'true')
                    changed = True
                if changed:
                    existing.save()
                continue

            dealer_obj = dealers[idx % len(dealers)] if dealers else None
            Vehicle.objects.create(
                slug=slug,
                brand=brand_obj,
                category=cat_obj,
                model_name=model,
                variant=badge,
                manufacturing_year=int(yr),
                registration_year=int(yr),
                fuel_type=fuel,
                transmission=trans,
                engine_capacity=engine,
                mileage=mileage_str,
                kilometres_driven=kms,
                color=ext_col,
                selling_price=price_inr,
                static_image_path=static_rel,
                dealer=dealer_obj,
                seller_name=dealer_obj.dealer_name if dealer_obj else 'VELOCITY MOTORS',
                seller_email=dealer_obj.email if dealer_obj else 'concierge@velocitymotors.in',
                seller_phone='+91 22 4900 8800',
                location=loc,
                status=Vehicle.STATUS_AVAILABLE,
                is_featured=(is_feat == 'true'),
                is_luxury=(is_lux == 'true'),
                specifications=f'Power: {power} | 0-100: {accel} | Top Speed: {top_spd} | Drivetrain: {drivetrain} | Interior: {int_col}',
                description=f'{yr} {b_name} {model} finished in {ext_col} over {int_col}. Verified showroom inventory.',
            )
