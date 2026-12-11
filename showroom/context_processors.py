from .models import Notification, Vehicle, WebsiteSetting


def admin_shell_context(request):
    """Provide global sidebar badges and website settings to admin templates."""
    if not request.path.startswith('/admin-panel'):
        return {}
    if not (request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser)):
        return {'site_settings': WebsiteSetting.objects.first()}

    return {
        'unread_notifications_count': Notification.objects.filter(is_read=False).count(),
        'pending_approvals_count': Vehicle.objects.filter(status=Vehicle.STATUS_PENDING).count(),
        'site_settings': WebsiteSetting.objects.first(),
    }
