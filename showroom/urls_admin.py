from django.urls import path
from . import views_admin_core, views_admin_ops

app_name = 'admin_panel'

urlpatterns = [
    # Auth
    path('login/', views_admin_core.admin_login_view, name='login'),
    path('logout/', views_admin_core.admin_logout_view, name='logout'),

    # Overview & Analytics
    path('', views_admin_core.dashboard_overview, name='overview'),
    path('analytics/', views_admin_core.analytics_view, name='analytics'),
    path('api/analytics/', views_admin_core.api_analytics_data, name='api_analytics'),
    path('api/search/', views_admin_core.api_global_search, name='api_search'),

    # Vehicle Management
    path('vehicles/', views_admin_core.vehicle_list_view, name='vehicles'),
    path('vehicles/add/', views_admin_core.vehicle_add_view, name='vehicle_add'),
    path('vehicles/pending/', views_admin_core.pending_approvals_view, name='pending_approvals'),
    path('vehicles/<int:pk>/', views_admin_core.vehicle_detail_view, name='vehicle_detail'),
    path('vehicles/<int:pk>/edit/', views_admin_core.vehicle_edit_view, name='vehicle_edit'),
    path('vehicles/<int:pk>/status/', views_admin_core.vehicle_status_action, name='vehicle_status'),
    path('vehicles/<int:pk>/delete/', views_admin_core.vehicle_delete_action, name='vehicle_delete'),

    # Brands & Categories
    path('brands/', views_admin_core.brand_list_view, name='brands'),
    path('brands/<int:pk>/toggle/', views_admin_core.brand_toggle_action, name='brand_toggle'),
    path('brands/<int:pk>/delete/', views_admin_core.brand_delete_action, name='brand_delete'),
    path('categories/', views_admin_core.category_list_view, name='categories'),
    path('categories/<int:pk>/delete/', views_admin_core.category_delete_action, name='category_delete'),

    # User Management
    path('customers/', views_admin_ops.customer_list_view, name='customers'),
    path('customers/<int:pk>/', views_admin_ops.customer_detail_view, name='customer_detail'),
    path('customers/<int:pk>/toggle-block/', views_admin_ops.customer_toggle_block, name='customer_toggle_block'),
    path('dealers/', views_admin_ops.dealer_list_view, name='dealers'),
    path('dealers/<int:pk>/', views_admin_ops.dealer_detail_view, name='dealer_detail'),
    path('dealers/<int:pk>/verify/', views_admin_ops.dealer_verify_action, name='dealer_verify'),
    path('sellers/', views_admin_ops.seller_list_view, name='sellers'),
    path('admin-users/', views_admin_ops.admin_users_view, name='admin_users'),

    # Transactions: Bookings, Payments, Sales, Refunds
    path('bookings/', views_admin_ops.booking_list_view, name='bookings'),
    path('bookings/<int:pk>/action/', views_admin_ops.booking_action_view, name='booking_action'),
    path('bookings/<int:pk>/receipt/', views_admin_ops.booking_receipt_view, name='booking_receipt'),
    path('payments/', views_admin_ops.payment_list_view, name='payments'),
    path('payments/<int:pk>/', views_admin_ops.payment_detail_view, name='payment_detail'),
    path('payments/<int:pk>/action/', views_admin_ops.payment_action_view, name='payment_action'),
    path('sales/', views_admin_ops.sales_list_view, name='sales'),
    path('refunds/', views_admin_ops.refund_list_view, name='refunds'),

    # Communication: Enquiries, Test Drives, Reviews, Notifications
    path('enquiries/', views_admin_ops.enquiry_list_view, name='enquiries'),
    path('enquiries/<int:pk>/action/', views_admin_ops.enquiry_action_view, name='enquiry_action'),
    path('test-drives/', views_admin_ops.test_drive_list_view, name='test_drives'),
    path('test-drives/<int:pk>/action/', views_admin_ops.test_drive_action_view, name='test_drive_action'),
    path('reviews/', views_admin_ops.review_list_view, name='reviews'),
    path('reviews/<int:pk>/action/', views_admin_ops.review_action_view, name='review_action'),
    path('notifications/', views_admin_ops.notification_list_view, name='notifications'),

    # Reports, Profile & Settings
    path('reports/', views_admin_ops.reports_view, name='reports'),
    path('reports/export-csv/', views_admin_ops.export_report_csv, name='export_csv'),
    path('profile/', views_admin_ops.admin_profile_view, name='profile'),
    path('settings/', views_admin_ops.website_settings_view, name='settings'),
]
