from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect


def admin_required(view_func):
    """Restrict access exclusively to authenticated staff/superuser administrators."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please sign in with your administrator credentials.')
            return redirect(f'/admin-panel/login/?next={request.path}')
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, 'Access denied. Administrator privileges are required.')
            return redirect('/admin-panel/login/')
        if not request.user.is_active:
            messages.error(request, 'Your administrator account is inactive.')
            return redirect('/admin-panel/login/')
        return view_func(request, *args, **kwargs)
    return _wrapped
