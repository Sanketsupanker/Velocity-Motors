from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from .models import Vehicle, VehicleBrand, VehicleCategory
from .views_payments import is_cashfree_configured


def page_home(request):
    return render(request, 'home.html')


def page_cars(request):
    return render(request, 'cars.html')


def page_car_details(request):
    return render(request, 'car_details.html', {
        'cashfree_configured': is_cashfree_configured(),
        'cashfree_env': getattr(settings, 'CASHFREE_ENV', 'sandbox'),
        'token_amounts': getattr(settings, 'BOOKING_TOKEN_AMOUNTS', [50000, 100000, 250000]),
        'downpayment_pcts': getattr(settings, 'BOOKING_DOWNPAYMENT_PCTS', [10, 20, 30, 50]),
    })


def page_luxury(request):
    return render(request, 'luxury.html')


def page_sell_car(request):
    return render(request, 'sell_car.html')


def page_about(request):
    return render(request, 'about.html')


def page_contact(request):
    return render(request, 'contact.html')


def page_login(request):
    return render(request, 'login.html')


def page_register(request):
    return render(request, 'register.html')


def page_wishlist(request):
    return render(request, 'wishlist.html')


def page_profile(request):
    return render(request, 'profile.html')


def api_public_vehicles(request):
    """Return only admin-approved/available/reserved vehicles, active brands, and categories from MySQL."""
    qs = Vehicle.objects.select_related('brand', 'category').filter(status__in=Vehicle.PUBLIC_STATUSES)
    vehicles = []
    for v in qs:
        feat_list = [x.strip() for x in (v.features or '').replace('\n', ',').split(',') if x.strip()]
        if not feat_list:
            feat_list = [f'{v.fuel_type} Powertrain', f'{v.transmission} Transmission', 'Verified Showroom Provenance']
        gallery = [v.image_url] + [img.image.url for img in v.images.all()[:4]]
        vehicles.append({
            'id': v.slug,
            'db_id': v.pk,
            'brand': v.brand.name,
            'model': v.model_name,
            'year': v.manufacturing_year,
            'priceDisplay': v.price_display,
            'priceValue': round(float(v.selling_price) / 10000000, 2),
            'fuel': v.fuel_type,
            'transmission': v.transmission,
            'bodyType': v.category.name,
            'featured': v.is_featured,
            'luxuryTier': v.is_luxury,
            'badge': v.variant or v.status,
            'mileage': v.mileage or f'{v.kilometres_driven:,} km',
            'power': v.engine_capacity or 'Showroom Spec',
            'acceleration': 'Showroom Spec',
            'topSpeed': 'Factory Spec',
            'engine': v.engine_capacity or f'{v.fuel_type} Engine',
            'drivetrain': 'All-Wheel / Rear Drive',
            'exteriorColor': v.color or 'Obsidian Black',
            'interiorColor': 'Bespoke Leather',
            'owners': f'{v.previous_owners} Owner(s)',
            'location': v.location,
            'status': v.status,
            'image': v.image_url,
            'gallery': gallery,
            'description': v.description or f'{v.manufacturing_year} {v.brand.name} {v.model_name}.',
            'features': feat_list,
        })

    brands = [
        {'name': b.name, 'code': b.code or b.name[:3].upper()}
        for b in VehicleBrand.objects.filter(is_active=True)
    ]
    categories = [
        {
            'name': c.name,
            'desc': c.description or 'Curated automotive silhouette',
            'image': c.image.url if c.image else '/static/images/categories/cat-suv.jpg',
        }
        for c in VehicleCategory.objects.filter(is_active=True)
    ]
    return JsonResponse({'vehicles': vehicles, 'brands': brands, 'bodyTypes': categories})
