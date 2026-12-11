from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils.text import slugify


class CustomerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    phone = models.CharField(max_length=24, blank=True)
    city = models.CharField(max_length=80, blank=True)
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)
    is_blocked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.user.email})"


class DealerProfile(models.Model):
    STATUS_PENDING = 'Pending'
    STATUS_VERIFIED = 'Verified'
    STATUS_REJECTED = 'Rejected'
    STATUS_SUSPENDED = 'Suspended'
    VERIFICATION_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_VERIFIED, 'Verified'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_SUSPENDED, 'Suspended'),
    ]

    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='dealer_profile')
    dealer_name = models.CharField(max_length=120)
    business_name = models.CharField(max_length=160)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=24)
    location = models.CharField(max_length=120)
    business_document = models.FileField(upload_to='dealer_docs/', blank=True, null=True)
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_CHOICES, default=STATUS_PENDING)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.business_name} ({self.verification_status})"


class VehicleBrand(models.Model):
    name = models.CharField(max_length=80, unique=True)
    code = models.CharField(max_length=12, blank=True)
    logo = models.ImageField(upload_to='brands/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class VehicleCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=220, blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Vehicle Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    STATUS_DRAFT = 'Draft'
    STATUS_PENDING = 'Pending Approval'
    STATUS_APPROVED = 'Approved'
    STATUS_AVAILABLE = 'Available'
    STATUS_RESERVED = 'Reserved'
    STATUS_SOLD = 'Sold'
    STATUS_REJECTED = 'Rejected'
    STATUS_UNAVAILABLE = 'Unavailable'

    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PENDING, 'Pending Approval'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_AVAILABLE, 'Available'),
        (STATUS_RESERVED, 'Reserved'),
        (STATUS_SOLD, 'Sold'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_UNAVAILABLE, 'Unavailable'),
    ]

    FUEL_CHOICES = [
        ('Petrol', 'Petrol'),
        ('Diesel', 'Diesel'),
        ('Hybrid', 'Hybrid'),
        ('Electric', 'Electric'),
    ]

    TRANSMISSION_CHOICES = [
        ('Automatic', 'Automatic'),
        ('Manual', 'Manual'),
    ]

    PUBLIC_STATUSES = [STATUS_APPROVED, STATUS_AVAILABLE, STATUS_RESERVED]

    slug = models.SlugField(max_length=160, unique=True, blank=True)
    brand = models.ForeignKey(VehicleBrand, on_delete=models.PROTECT, related_name='vehicles')
    category = models.ForeignKey(VehicleCategory, on_delete=models.PROTECT, related_name='vehicles')
    model_name = models.CharField(max_length=120)
    variant = models.CharField(max_length=120, blank=True)
    manufacturing_year = models.PositiveIntegerField(default=2024)
    registration_year = models.PositiveIntegerField(default=2024)

    fuel_type = models.CharField(max_length=24, choices=FUEL_CHOICES, default='Petrol')
    transmission = models.CharField(max_length=24, choices=TRANSMISSION_CHOICES, default='Automatic')
    engine_capacity = models.CharField(max_length=80, blank=True)
    mileage = models.CharField(max_length=40, blank=True)
    kilometres_driven = models.PositiveIntegerField(default=0)
    previous_owners = models.PositiveSmallIntegerField(default=1)
    color = models.CharField(max_length=80, blank=True)

    selling_price = models.DecimalField(max_digits=14, decimal_places=2, help_text='Price in INR')
    original_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    is_negotiable = models.BooleanField(default=False)

    description = models.TextField(blank=True)
    features = models.TextField(blank=True, help_text='Comma-separated or newline-separated features')
    specifications = models.TextField(blank=True)

    main_image = models.ImageField(upload_to='vehicles/', blank=True, null=True)
    static_image_path = models.CharField(max_length=255, blank=True)

    seller_name = models.CharField(max_length=120, blank=True)
    seller_email = models.EmailField(blank=True)
    seller_phone = models.CharField(max_length=24, blank=True)
    dealer = models.ForeignKey(DealerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='vehicles')
    submitted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='submitted_vehicles')
    location = models.CharField(max_length=120, default='Mumbai Flagship Gallery')

    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=STATUS_AVAILABLE, db_index=True)
    rejection_reason = models.TextField(blank=True)
    is_featured = models.BooleanField(default=False)
    is_luxury = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.brand.name}-{self.model_name}-{self.manufacturing_year}")
            slug_candidate = base
            idx = 1
            while Vehicle.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                idx += 1
                slug_candidate = f"{base}-{idx}"
            self.slug = slug_candidate
        super().save(*args, **kwargs)

    @property
    def image_url(self):
        if self.main_image:
            return self.main_image.url
        if self.static_image_path:
            return f"{settings.STATIC_URL}{self.static_image_path.lstrip('/')}"
        return f"{settings.STATIC_URL}images/cars/porsche-911-carrera.jpg"

    @property
    def price_display(self):
        val = float(self.selling_price)
        if val >= 10000000:
            return f"₹{val / 10000000:.2f} Cr"
        if val >= 100000:
            return f"₹{val / 100000:.1f} L"
        return f"₹{int(val):,}"

    @property
    def full_name(self):
        parts = [str(self.manufacturing_year), self.brand.name, self.model_name]
        if self.variant:
            parts.append(self.variant)
        return " ".join(parts)

    def __str__(self):
        return f"{self.brand.name} {self.model_name} ({self.manufacturing_year}) - {self.status}"


class VehicleImage(models.Model):
    TYPE_EXTERIOR = 'Exterior'
    TYPE_INTERIOR = 'Interior'
    TYPE_DASHBOARD = 'Dashboard'
    TYPE_ADDITIONAL = 'Additional'
    IMAGE_TYPE_CHOICES = [
        (TYPE_EXTERIOR, 'Exterior'),
        (TYPE_INTERIOR, 'Interior'),
        (TYPE_DASHBOARD, 'Dashboard'),
        (TYPE_ADDITIONAL, 'Additional'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='vehicles/gallery/')
    image_type = models.CharField(max_length=24, choices=IMAGE_TYPE_CHOICES, default=TYPE_EXTERIOR)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.vehicle.model_name} - {self.image_type}"


class VehicleStatusLog(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='status_logs')
    old_status = models.CharField(max_length=30, blank=True)
    new_status = models.CharField(max_length=30)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    note = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-changed_at']


class Booking(models.Model):
    PAY_PENDING = 'Pending'
    PAY_SUCCESS = 'Successful'
    PAY_FAILED = 'Failed'
    PAY_REFUNDED = 'Refunded'
    PAYMENT_STATUS_CHOICES = [
        (PAY_PENDING, 'Pending'),
        (PAY_SUCCESS, 'Successful'),
        (PAY_FAILED, 'Failed'),
        (PAY_REFUNDED, 'Refunded'),
    ]

    BOOK_PENDING = 'Pending'
    BOOK_CONFIRMED = 'Confirmed'
    BOOK_CANCELLED = 'Cancelled'
    BOOK_COMPLETED = 'Completed'
    BOOK_REFUNDED = 'Refunded'
    BOOKING_STATUS_CHOICES = [
        (BOOK_PENDING, 'Pending'),
        (BOOK_CONFIRMED, 'Confirmed'),
        (BOOK_CANCELLED, 'Cancelled'),
        (BOOK_COMPLETED, 'Completed'),
        (BOOK_REFUNDED, 'Refunded'),
    ]

    booking_code = models.CharField(max_length=32, unique=True, blank=True)
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name='bookings')
    dealer = models.ForeignKey(DealerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings')
    booking_date = models.DateTimeField(auto_now_add=True)
    booking_type = models.CharField(max_length=30, default='Token Reservation')
    booking_amount = models.DecimalField(max_digits=14, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default=PAY_PENDING)
    booking_status = models.CharField(max_length=20, choices=BOOKING_STATUS_CHOICES, default=BOOK_PENDING)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-booking_date']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.booking_code:
            self.booking_code = f"VM-BK-{1000 + self.pk}"
            Booking.objects.filter(pk=self.pk).update(booking_code=self.booking_code)

    def __str__(self):
        return f"{self.booking_code or self.pk} - {self.vehicle.model_name}"


class Payment(models.Model):
    STATUS_PENDING = 'Pending'
    STATUS_SUCCESS = 'Successful'
    STATUS_FAILED = 'Failed'
    STATUS_CANCELLED = 'Cancelled'
    STATUS_REFUNDED = 'Refunded'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_SUCCESS, 'Successful'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_REFUNDED, 'Refunded'),
    ]

    transaction_id = models.CharField(max_length=64, unique=True)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='payments')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    gateway_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=40, default='Cashfree')
    currency = models.CharField(max_length=10, default='INR')
    cashfree_order_id = models.CharField(max_length=80, blank=True, db_index=True)
    cashfree_payment_id = models.CharField(max_length=80, blank=True, db_index=True)
    payment_session_id = models.CharField(max_length=200, blank=True)
    payment_verified = models.BooleanField(default=False)
    # Preserved historical Razorpay columns (read-only archive)
    razorpay_order_id = models.CharField(max_length=80, blank=True, db_index=True)
    razorpay_payment_id = models.CharField(max_length=80, blank=True, db_index=True)
    razorpay_signature = models.CharField(max_length=160, blank=True)
    payment_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    refund_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-payment_date']

    def __str__(self):
        return f"{self.transaction_id} ({self.status})"


class CashfreeWebhookEvent(models.Model):
    """Stores processed Cashfree webhook events to guarantee idempotency."""
    event_id = models.CharField(max_length=120, unique=True)
    event_type = models.CharField(max_length=80)
    cashfree_order_id = models.CharField(max_length=80, blank=True)
    cashfree_payment_id = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=40, default='processed')
    notes = models.TextField(blank=True)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-processed_at']

    def __str__(self):
        return f"{self.event_id} ({self.event_type})"


class RazorpayWebhookEvent(models.Model):
    """Stores processed Razorpay webhook event IDs to guarantee idempotency."""
    event_id = models.CharField(max_length=120, unique=True)
    event_type = models.CharField(max_length=80)
    razorpay_order_id = models.CharField(max_length=80, blank=True)
    razorpay_payment_id = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=40, default='processed')
    notes = models.TextField(blank=True)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-processed_at']

    def __str__(self):
        return f"{self.event_id} ({self.event_type})"


class Sale(models.Model):
    STATUS_COMPLETED = 'Completed'
    STATUS_PENDING = 'Pending'
    STATUS_CANCELLED = 'Cancelled'
    STATUS_CHOICES = [
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_PENDING, 'Pending'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    sale_code = models.CharField(max_length=32, unique=True, blank=True)
    vehicle = models.OneToOneField(Vehicle, on_delete=models.PROTECT, related_name='sale_record')
    booking = models.ForeignKey(Booking, on_delete=models.SET_NULL, null=True, blank=True, related_name='sales')
    buyer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='purchases')
    seller_dealer = models.CharField(max_length=160)
    sale_price = models.DecimalField(max_digits=14, decimal_places=2)
    booking_date = models.DateTimeField()
    completion_date = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_COMPLETED)

    class Meta:
        ordering = ['-completion_date']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.sale_code:
            self.sale_code = f"VM-SL-{2000 + self.pk}"
            Sale.objects.filter(pk=self.pk).update(sale_code=self.sale_code)


class Enquiry(models.Model):
    STATUS_NEW = 'New'
    STATUS_IN_PROGRESS = 'In Progress'
    STATUS_RESPONDED = 'Responded'
    STATUS_CLOSED = 'Closed'
    STATUS_CHOICES = [
        (STATUS_NEW, 'New'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_RESPONDED, 'Responded'),
        (STATUS_CLOSED, 'Closed'),
    ]

    enquiry_code = models.CharField(max_length=32, unique=True, blank=True)
    customer_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=24, blank=True)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='enquiries')
    dealer = models.ForeignKey(DealerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='enquiries')
    message = models.TextField()
    reply_message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Enquiries'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.enquiry_code:
            self.enquiry_code = f"VM-ENQ-{3000 + self.pk}"
            Enquiry.objects.filter(pk=self.pk).update(enquiry_code=self.enquiry_code)


class TestDriveRequest(models.Model):
    STATUS_PENDING = 'Pending'
    STATUS_APPROVED = 'Approved'
    STATUS_REJECTED = 'Rejected'
    STATUS_RESCHEDULED = 'Rescheduled'
    STATUS_COMPLETED = 'Completed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_RESCHEDULED, 'Rescheduled'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    request_code = models.CharField(max_length=32, unique=True, blank=True)
    customer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='test_drives')
    customer_name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=24)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='test_drives')
    dealer = models.ForeignKey(DealerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='test_drives')
    preferred_date = models.DateField()
    preferred_time = models.CharField(max_length=32, default='11:00 AM')
    location = models.CharField(max_length=120, default='Mumbai Flagship Gallery')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.request_code:
            self.request_code = f"VM-TD-{4000 + self.pk}"
            TestDriveRequest.objects.filter(pk=self.pk).update(request_code=self.request_code)


class Review(models.Model):
    STATUS_PENDING = 'Pending'
    STATUS_APPROVED = 'Approved'
    STATUS_REJECTED = 'Rejected'
    STATUS_HIDDEN = 'Hidden'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_HIDDEN, 'Hidden'),
    ]

    customer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name = models.CharField(max_length=120)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField(default=5)
    comment = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class Notification(models.Model):
    title = models.CharField(max_length=160)
    message = models.TextField()
    category = models.CharField(max_length=40, default='System')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class ActivityLog(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action_type = models.CharField(max_length=60)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class WebsiteSetting(models.Model):
    site_name = models.CharField(max_length=120, default='VELOCITY MOTORS')
    tagline = models.CharField(max_length=200, default='Find Your Drive. Own Your Journey.')
    logo = models.ImageField(upload_to='settings/', blank=True, null=True)
    contact_email = models.EmailField(default='concierge@velocitymotors.in')
    contact_phone = models.CharField(max_length=32, default='+91 22 4900 8800')
    business_address = models.CharField(max_length=240, default='Oceanic Tower, Worli Sea Face, Mumbai 400018')
    instagram_url = models.URLField(blank=True, default='https://instagram.com')
    youtube_url = models.URLField(blank=True, default='https://youtube.com')
    linkedin_url = models.URLField(blank=True, default='https://linkedin.com')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.site_name
