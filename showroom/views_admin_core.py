from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import admin_required
from .models import (
    ActivityLog,
    Booking,
    DealerProfile,
    Notification,
    Payment,
    Sale,
    Vehicle,
    VehicleBrand,
    VehicleCategory,
    VehicleImage,
    VehicleStatusLog,
)


def _log_activity(user, action_type, description):
    ActivityLog.objects.create(actor=user, action_type=action_type, description=description)


def admin_login_view(request):
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        return redirect('admin_panel:overview')

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        remember_me = request.POST.get('remember_me') == 'on'

        user_obj = User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier)).first()
        user = authenticate(request, username=user_obj.username if user_obj else identifier, password=password)

        if user is None:
            messages.error(request, 'Invalid email/username or password.')
        elif not (user.is_staff or user.is_superuser):
            messages.error(request, 'Access denied. Only authorized administrators may sign in here.')
        elif not user.is_active:
            messages.error(request, 'This administrator account is currently disabled.')
        else:
            login(request, user)
            if not remember_me:
                request.session.set_expiry(0)
            _log_activity(user, 'Admin Login', f'Administrator {user.username} signed into the Admin Console.')
            next_url = request.GET.get('next') or request.POST.get('next') or ''
            if next_url.startswith('/admin-panel'):
                return redirect(next_url)
            return redirect('admin_panel:overview')

    return render(request, 'admin_panel/login.html', {'next_url': request.GET.get('next', '')})


def admin_logout_view(request):
    if request.user.is_authenticated:
        _log_activity(request.user, 'Admin Logout', f'Administrator {request.user.username} signed out.')
    logout(request)
    messages.info(request, 'You have been signed out safely.')
    return redirect('admin_panel:login')


def _build_chart_payload(range_key='6m', start_str='', end_str=''):
    now = timezone.now()
    if range_key == '7d':
        start_dt = now - timedelta(days=7)
    elif range_key == '30d':
        start_dt = now - timedelta(days=30)
    elif range_key == 'year':
        start_dt = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    elif range_key == 'custom' and start_str and end_str:
        try:
            start_dt = datetime.strptime(start_str, '%Y-%m-%d')
            end_dt = datetime.strptime(end_str, '%Y-%m-%d') + timedelta(days=1)
            if timezone.is_naive(start_dt) and timezone.is_aware(now):
                start_dt = timezone.make_aware(start_dt)
                end_dt = timezone.make_aware(end_dt)
        except ValueError:
            start_dt = now - timedelta(days=180)
            end_dt = now
    else:
        start_dt = now - timedelta(days=180)
        end_dt = now

    if range_key != 'custom':
        end_dt = now

    sales_qs = Sale.objects.filter(
        status=Sale.STATUS_COMPLETED,
        completion_date__gte=start_dt,
        completion_date__lte=end_dt,
    )
    monthly_sales = (
        sales_qs.annotate(month=TruncMonth('completion_date'))
        .values('month')
        .annotate(revenue=Sum('sale_price'), count=Count('id'))
        .order_by('month')
    )

    labels = [m['month'].strftime('%b %Y') for m in monthly_sales if m['month']]
    revenues = [round(float(m['revenue'] or 0) / 10000000, 2) for m in monthly_sales]
    sale_counts = [m['count'] for m in monthly_sales]

    listing_trends = (
        Vehicle.objects.filter(created_at__gte=start_dt, created_at__lte=end_dt)
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )
    listing_labels = [m['month'].strftime('%b %Y') for m in listing_trends if m['month']]
    listing_counts = [m['count'] for m in listing_trends]

    booking_stats = (
        Booking.objects.filter(booking_date__gte=start_dt, booking_date__lte=end_dt)
        .values('booking_status')
        .annotate(count=Count('id'))
    )
    booking_labels = [b['booking_status'] for b in booking_stats]
    booking_counts = [b['count'] for b in booking_stats]

    return {
        'labels': labels or ['No Sales'],
        'revenues_cr': revenues or [0],
        'sale_counts': sale_counts or [0],
        'listing_labels': listing_labels or ['No Listings'],
        'listing_counts': listing_counts or [0],
        'booking_labels': booking_labels or ['No Bookings'],
        'booking_counts': booking_counts or [0],
    }


@admin_required
def dashboard_overview(request):
    now = timezone.now()
    last_30 = now - timedelta(days=30)

    total_vehicles = Vehicle.objects.count()
    available_vehicles = Vehicle.objects.filter(status__in=[Vehicle.STATUS_AVAILABLE, Vehicle.STATUS_APPROVED]).count()
    sold_vehicles = Vehicle.objects.filter(status=Vehicle.STATUS_SOLD).count()
    reserved_vehicles = Vehicle.objects.filter(status=Vehicle.STATUS_RESERVED).count()
    total_customers = User.objects.filter(is_staff=False, is_superuser=False).count()
    registered_dealers = DealerProfile.objects.count()
    pending_approvals = Vehicle.objects.filter(status=Vehicle.STATUS_PENDING).count()
    total_bookings = Booking.objects.count()

    new_vehicles_30d = Vehicle.objects.filter(created_at__gte=last_30).count()
    new_customers_30d = User.objects.filter(is_staff=False, date_joined__gte=last_30).count()
    new_bookings_30d = Booking.objects.filter(booking_date__gte=last_30).count()
    verified_dealers = DealerProfile.objects.filter(verification_status=DealerProfile.STATUS_VERIFIED).count()

    total_revenue = Sale.objects.filter(status=Sale.STATUS_COMPLETED).aggregate(s=Sum('sale_price'))['s'] or 0

    kpis = [
        {'label': 'Total Vehicles', 'value': total_vehicles, 'trend': f'+{new_vehicles_30d} in 30d', 'icon': 'car', 'tone': 'neutral'},
        {'label': 'Available Vehicles', 'value': available_vehicles, 'trend': 'Ready for sale', 'icon': 'check', 'tone': 'green'},
        {'label': 'Sold Vehicles', 'value': sold_vehicles, 'trend': f"₹{float(total_revenue)/10000000:.2f} Cr rev", 'icon': 'award', 'tone': 'red'},
        {'label': 'Reserved Vehicles', 'value': reserved_vehicles, 'trend': 'Active token holds', 'icon': 'lock', 'tone': 'orange'},
        {'label': 'Total Customers', 'value': total_customers, 'trend': f'+{new_customers_30d} in 30d', 'icon': 'users', 'tone': 'neutral'},
        {'label': 'Registered Dealers', 'value': registered_dealers, 'trend': f'{verified_dealers} verified', 'icon': 'building', 'tone': 'green'},
        {'label': 'Pending Approvals', 'value': pending_approvals, 'trend': 'Needs review', 'icon': 'clock', 'tone': 'orange'},
        {'label': 'Total Bookings', 'value': total_bookings, 'trend': f'+{new_bookings_30d} in 30d', 'icon': 'calendar', 'tone': 'red'},
    ]

    recent_bookings = Booking.objects.select_related('customer', 'vehicle')[:6]
    recent_listings = Vehicle.objects.select_related('brand', 'category', 'dealer')[:6]
    recent_activities = ActivityLog.objects.select_related('actor')[:8]

    return render(request, 'admin_panel/overview.html', {
        'page_title': 'Dashboard Overview',
        'kpis': kpis,
        'recent_bookings': recent_bookings,
        'recent_listings': recent_listings,
        'recent_activities': recent_activities,
        'chart_data': _build_chart_payload('6m'),
    })


@admin_required
def analytics_view(request):
    range_key = request.GET.get('range', '6m')
    start_str = request.GET.get('start', '')
    end_str = request.GET.get('end', '')
    return render(request, 'admin_panel/analytics.html', {
        'page_title': 'Sales & Inventory Analytics',
        'range_key': range_key,
        'start_str': start_str,
        'end_str': end_str,
        'chart_data': _build_chart_payload(range_key, start_str, end_str),
        'brand_breakdown': VehicleBrand.objects.annotate(v_count=Count('vehicles')).order_by('-v_count')[:8],
    })


@admin_required
def api_analytics_data(request):
    range_key = request.GET.get('range', '6m')
    start_str = request.GET.get('start', '')
    end_str = request.GET.get('end', '')
    return JsonResponse(_build_chart_payload(range_key, start_str, end_str))


@admin_required
def api_global_search(request):
    q = request.GET.get('q', '').strip()
    if not q:
        return JsonResponse({'results': []})
    vehicles = Vehicle.objects.select_related('brand').filter(
        Q(model_name__icontains=q) | Q(brand__name__icontains=q) | Q(location__icontains=q)
    )[:5]
    bookings = Booking.objects.select_related('customer', 'vehicle').filter(
        Q(booking_code__icontains=q) | Q(customer__username__icontains=q) | Q(customer__email__icontains=q)
    )[:4]
    results = [
        {'type': 'Vehicle', 'title': f'{v.brand.name} {v.model_name} ({v.status})', 'url': f'/admin-panel/vehicles/{v.pk}/'}
        for v in vehicles
    ] + [
        {'type': 'Booking', 'title': f'{b.booking_code} — {b.vehicle.model_name}', 'url': '/admin-panel/bookings/'}
        for b in bookings
    ]
    return JsonResponse({'results': results})


@admin_required
def vehicle_list_view(request):
    qs = Vehicle.objects.select_related('brand', 'category', 'dealer').all()

    q = request.GET.get('q', '').strip()
    brand_id = request.GET.get('brand', '')
    model_q = request.GET.get('model', '').strip()
    year = request.GET.get('year', '')
    fuel = request.GET.get('fuel', '')
    transmission = request.GET.get('transmission', '')
    status = request.GET.get('status', '')
    location = request.GET.get('location', '').strip()
    price_band = request.GET.get('price', '')
    sort = request.GET.get('sort', '-created_at')

    if q:
        qs = qs.filter(Q(model_name__icontains=q) | Q(brand__name__icontains=q) | Q(variant__icontains=q) | Q(seller_name__icontains=q))
    if brand_id:
        qs = qs.filter(brand_id=brand_id)
    if model_q:
        qs = qs.filter(model_name__icontains=model_q)
    if year:
        qs = qs.filter(manufacturing_year=year)
    if fuel:
        qs = qs.filter(fuel_type=fuel)
    if transmission:
        qs = qs.filter(transmission=transmission)
    if status:
        qs = qs.filter(status=status)
    if location:
        qs = qs.filter(location__icontains=location)
    if price_band == 'under-1.5':
        qs = qs.filter(selling_price__lt=15000000)
    elif price_band == '1.5-3.0':
        qs = qs.filter(selling_price__gte=15000000, selling_price__lte=30000000)
    elif price_band == 'above-3.0':
        qs = qs.filter(selling_price__gt=30000000)

    allowed_sorts = {'-created_at', 'selling_price', '-selling_price', '-manufacturing_year', 'brand__name'}
    qs = qs.order_by(sort if sort in allowed_sorts else '-created_at')

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_panel/vehicles_list.html', {
        'page_title': 'All Vehicles',
        'total_matching': qs.count(),
        'page_obj': page_obj,
        'brands': VehicleBrand.objects.all(),
        'status_choices': [c[0] for c in Vehicle.STATUS_CHOICES],
        'filters': request.GET,
    })


def _save_vehicle_from_post(request, vehicle=None):
    is_new = vehicle is None
    if is_new:
        vehicle = Vehicle()

    brand = get_object_or_404(VehicleBrand, pk=request.POST.get('brand'))
    category = get_object_or_404(VehicleCategory, pk=request.POST.get('category'))
    model_name = request.POST.get('model_name', '').strip()
    if not model_name:
        raise ValueError('Model name is required.')

    try:
        raw_price = request.POST.get('selling_price', '0').strip().replace(',', '')
        selling_price = Decimal(raw_price)
    except InvalidOperation:
        raise ValueError('Selling price must be a valid number.')
    if selling_price <= 0:
        raise ValueError('Selling price must be greater than zero.')

    orig_raw = request.POST.get('original_price', '').strip().replace(',', '')
    original_price = Decimal(orig_raw) if orig_raw else None

    vehicle.brand = brand
    vehicle.category = category
    vehicle.model_name = model_name
    vehicle.variant = request.POST.get('variant', '').strip()
    vehicle.manufacturing_year = int(request.POST.get('manufacturing_year') or 2024)
    vehicle.registration_year = int(request.POST.get('registration_year') or vehicle.manufacturing_year)
    vehicle.fuel_type = request.POST.get('fuel_type', 'Petrol')
    vehicle.transmission = request.POST.get('transmission', 'Automatic')
    vehicle.engine_capacity = request.POST.get('engine_capacity', '').strip()
    vehicle.mileage = request.POST.get('mileage', '').strip()
    vehicle.kilometres_driven = int(request.POST.get('kilometres_driven') or 0)
    vehicle.previous_owners = int(request.POST.get('previous_owners') or 1)
    vehicle.color = request.POST.get('color', '').strip()
    vehicle.selling_price = selling_price
    vehicle.original_price = original_price
    vehicle.is_negotiable = request.POST.get('is_negotiable') == 'on'
    vehicle.description = request.POST.get('description', '').strip()
    vehicle.features = request.POST.get('features', '').strip()
    vehicle.specifications = request.POST.get('specifications', '').strip()
    vehicle.seller_name = request.POST.get('seller_name', '').strip()
    vehicle.seller_email = request.POST.get('seller_email', '').strip()
    vehicle.seller_phone = request.POST.get('seller_phone', '').strip()
    vehicle.location = request.POST.get('location', 'Mumbai Flagship Gallery').strip()
    vehicle.is_featured = request.POST.get('is_featured') == 'on'
    vehicle.is_luxury = request.POST.get('is_luxury') == 'on'

    dealer_id = request.POST.get('dealer')
    vehicle.dealer = DealerProfile.objects.filter(pk=dealer_id).first() if dealer_id else None

    action = request.POST.get('submit_action', 'save')
    old_status = '' if is_new else vehicle.status
    if action == 'draft':
        vehicle.status = Vehicle.STATUS_DRAFT
    elif action == 'publish':
        vehicle.status = Vehicle.STATUS_AVAILABLE
    elif is_new:
        vehicle.status = request.POST.get('status', Vehicle.STATUS_AVAILABLE)
    else:
        vehicle.status = request.POST.get('status', vehicle.status)

    if request.FILES.get('main_image'):
        vehicle.main_image = request.FILES['main_image']

    vehicle.save()

    for field_name, img_type in [
        ('exterior_images', VehicleImage.TYPE_EXTERIOR),
        ('interior_images', VehicleImage.TYPE_INTERIOR),
        ('dashboard_images', VehicleImage.TYPE_DASHBOARD),
        ('additional_images', VehicleImage.TYPE_ADDITIONAL),
    ]:
        for f in request.FILES.getlist(field_name):
            VehicleImage.objects.create(vehicle=vehicle, image=f, image_type=img_type)

    if is_new or old_status != vehicle.status:
        VehicleStatusLog.objects.create(
            vehicle=vehicle,
            old_status=old_status,
            new_status=vehicle.status,
            changed_by=request.user,
            note='Saved via Admin Vehicle Form',
        )

    return vehicle


@admin_required
def vehicle_add_view(request):
    if request.method == 'POST':
        try:
            v = _save_vehicle_from_post(request)
            _log_activity(request.user, 'Vehicle Created', f'Added {v.full_name} ({v.status}).')
            messages.success(request, f'Vehicle "{v.full_name}" saved ({v.status}).')
            return redirect('admin_panel:vehicles')
        except (ValueError, InvalidOperation) as exc:
            messages.error(request, str(exc))

    return render(request, 'admin_panel/vehicle_form.html', {
        'page_title': 'Add New Vehicle',
        'brands': VehicleBrand.objects.filter(is_active=True),
        'categories': VehicleCategory.objects.filter(is_active=True),
        'dealers': DealerProfile.objects.all(),
        'status_choices': [c[0] for c in Vehicle.STATUS_CHOICES],
    })


@admin_required
def vehicle_edit_view(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    if request.method == 'POST':
        try:
            v = _save_vehicle_from_post(request, vehicle=vehicle)
            _log_activity(request.user, 'Vehicle Updated', f'Updated {v.full_name} ({v.status}).')
            messages.success(request, f'Vehicle "{v.full_name}" updated.')
            return redirect('admin_panel:vehicle_detail', pk=v.pk)
        except (ValueError, InvalidOperation) as exc:
            messages.error(request, str(exc))

    return render(request, 'admin_panel/vehicle_form.html', {
        'page_title': f'Edit {vehicle.brand.name} {vehicle.model_name}',
        'vehicle': vehicle,
        'brands': VehicleBrand.objects.all(),
        'categories': VehicleCategory.objects.all(),
        'dealers': DealerProfile.objects.all(),
        'status_choices': [c[0] for c in Vehicle.STATUS_CHOICES],
    })


@admin_required
def vehicle_detail_view(request, pk):
    vehicle = get_object_or_404(Vehicle.objects.select_related('brand', 'category', 'dealer'), pk=pk)
    return render(request, 'admin_panel/vehicle_detail.html', {
        'page_title': f'{vehicle.brand.name} {vehicle.model_name}',
        'vehicle': vehicle,
        'gallery': vehicle.images.all(),
        'status_logs': vehicle.status_logs.select_related('changed_by')[:15],
    })


@admin_required
def pending_approvals_view(request):
    pending = Vehicle.objects.select_related('brand', 'category', 'dealer').filter(status=Vehicle.STATUS_PENDING)
    return render(request, 'admin_panel/pending_approvals.html', {
        'page_title': 'Pending Vehicle Approvals',
        'pending_vehicles': pending,
    })


@admin_required
@require_POST
def vehicle_status_action(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    new_status = request.POST.get('status', '').strip()
    reason = request.POST.get('reason', '').strip()
    valid_statuses = {c[0] for c in Vehicle.STATUS_CHOICES}

    if new_status not in valid_statuses:
        messages.error(request, 'Invalid vehicle status requested.')
        return redirect(request.META.get('HTTP_REFERER', '/admin-panel/vehicles/'))

    old_status = vehicle.status
    vehicle.status = new_status
    if reason:
        vehicle.rejection_reason = reason
    vehicle.save()

    VehicleStatusLog.objects.create(
        vehicle=vehicle,
        old_status=old_status,
        new_status=new_status,
        changed_by=request.user,
        note=reason or f'Status changed to {new_status}',
    )
    _log_activity(request.user, 'Vehicle Status Changed', f'{vehicle.full_name}: {old_status} → {new_status}.')
    messages.success(request, f'{vehicle.brand.name} {vehicle.model_name} updated to {new_status}.')
    return redirect(request.META.get('HTTP_REFERER', '/admin-panel/vehicles/'))


@admin_required
@require_POST
def vehicle_delete_action(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    name = vehicle.full_name
    try:
        vehicle.delete()
        _log_activity(request.user, 'Vehicle Deleted', f'Deleted vehicle {name}.')
        messages.success(request, f'Vehicle "{name}" deleted.')
    except ProtectedError:
        messages.error(request, f'Cannot delete "{name}" because bookings or sales depend on it. Mark it Unavailable instead.')
    return redirect('admin_panel:vehicles')


@admin_required
def brand_list_view(request):
    if request.method == 'POST':
        brand_id = request.POST.get('brand_id')
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip().upper()
        if not name:
            messages.error(request, 'Brand name is required.')
        elif VehicleBrand.objects.filter(name__iexact=name).exclude(pk=brand_id or 0).exists():
            messages.error(request, f'Brand "{name}" already exists.')
        else:
            brand = get_object_or_404(VehicleBrand, pk=brand_id) if brand_id else VehicleBrand()
            brand.name = name
            brand.code = code or name[:3].upper()
            if request.FILES.get('logo'):
                brand.logo = request.FILES['logo']
            brand.save()
            _log_activity(request.user, 'Brand Saved', f'Saved brand {brand.name}.')
            messages.success(request, f'Brand "{brand.name}" saved.')
        return redirect('admin_panel:brands')

    brands = VehicleBrand.objects.annotate(vehicle_count=Count('vehicles'))
    return render(request, 'admin_panel/brands.html', {'page_title': 'Brand Management', 'brands': brands})


@admin_required
@require_POST
def brand_toggle_action(request, pk):
    brand = get_object_or_404(VehicleBrand, pk=pk)
    brand.is_active = not brand.is_active
    brand.save()
    messages.success(request, f'{brand.name} is now {"Active" if brand.is_active else "Inactive"}.')
    return redirect('admin_panel:brands')


@admin_required
@require_POST
def brand_delete_action(request, pk):
    brand = get_object_or_404(VehicleBrand, pk=pk)
    try:
        name = brand.name
        brand.delete()
        messages.success(request, f'Brand "{name}" deleted.')
    except ProtectedError:
        messages.error(request, f'Cannot delete "{brand.name}" because existing vehicles depend on it.')
    return redirect('admin_panel:brands')


@admin_required
def category_list_view(request):
    if request.method == 'POST':
        cat_id = request.POST.get('category_id')
        name = request.POST.get('name', '').strip()
        desc = request.POST.get('description', '').strip()
        if not name:
            messages.error(request, 'Category name is required.')
        elif VehicleCategory.objects.filter(name__iexact=name).exclude(pk=cat_id or 0).exists():
            messages.error(request, f'Category "{name}" already exists.')
        else:
            cat = get_object_or_404(VehicleCategory, pk=cat_id) if cat_id else VehicleCategory()
            cat.name = name
            cat.description = desc
            cat.save()
            _log_activity(request.user, 'Category Saved', f'Saved category {cat.name}.')
            messages.success(request, f'Category "{cat.name}" saved.')
        return redirect('admin_panel:categories')

    categories = VehicleCategory.objects.annotate(vehicle_count=Count('vehicles'))
    return render(request, 'admin_panel/categories.html', {'page_title': 'Category Management', 'categories': categories})


@admin_required
@require_POST
def category_delete_action(request, pk):
    cat = get_object_or_404(VehicleCategory, pk=pk)
    try:
        name = cat.name
        cat.delete()
        messages.success(request, f'Category "{name}" deleted.')
    except ProtectedError:
        messages.error(request, f'Cannot delete "{cat.name}" because existing vehicles depend on it.')
    return redirect('admin_panel:categories')
