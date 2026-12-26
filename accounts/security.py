from ipaddress import ip_address

from django.conf import settings
from django.contrib.auth import logout
from django.db.models import F
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters

from .models import SecurityEvent, SignInWindow

STAFF_ACTIVITY_KEY = 'staff_last_activity_at'
SIGN_IN_LIMIT = 10
SIGN_IN_WINDOW_SECONDS = 300

LOGIN_SURFACES = {
    'admin:login': SecurityEvent.Surface.ADMIN,
    'accounts:login': SecurityEvent.Surface.STOREFRONT,
}


def _normalized_ip(value):
    try:
        address = ip_address(value.strip())
    except ValueError:
        return None
    if '%' in str(address):
        return None
    return str(getattr(address, 'ipv4_mapped', None) or address)


def _client_ip(request):
    peer = _normalized_ip(request.META.get('REMOTE_ADDR', ''))
    if peer and any(peer == _normalized_ip(proxy) for proxy in settings.TRUSTED_LOGIN_PROXY_IPS):
        # A configured proxy must overwrite the header with one verified client IP.
        return _normalized_ip(request.META.get('HTTP_X_FORWARDED_FOR', '')) or peer
    return peer


def _record(kind, surface, source, account_id=None):
    SecurityEvent.objects.create(kind=kind, surface=surface, ip_address=source, account_id=account_id)


def _throttle_sign_in(source, surface, now):
    current_time = int(now)
    window_start = current_time - current_time % SIGN_IN_WINDOW_SECONDS
    bucket, _ = SignInWindow.objects.get_or_create(source=source or '', started_at=window_start)
    bucket_query = SignInWindow.objects.filter(pk=bucket.pk)
    if bucket_query.filter(attempts__lt=SIGN_IN_LIMIT).update(attempts=F('attempts') + 1):
        return None

    # Keep one event per source and window even if the blocked requests continue.
    if bucket_query.filter(attempts=SIGN_IN_LIMIT).update(attempts=SIGN_IN_LIMIT + 1):
        _record(SecurityEvent.Kind.SIGN_IN_THROTTLED, surface, source)
    return HttpResponse(
        'Too many sign-in attempts. Please try again in a few minutes.',
        status=429,
        content_type='text/plain; charset=utf-8',
        headers={
            'Retry-After': str(window_start + SIGN_IN_WINDOW_SECONDS - current_time),
            'Cache-Control': 'no-store',
        },
    )


@sensitive_post_parameters()
def _process_sign_in(request, surface, now):
    source = _client_ip(request)
    response = _throttle_sign_in(source, surface, now)
    if response is not None:
        return response
    request._audited_sign_in = (surface, source)
    return None


class AccountSecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        attempt = getattr(request, '_audited_sign_in', None)
        if attempt:
            surface, source = attempt
            if response.status_code == 200:
                _record(SecurityEvent.Kind.SIGN_IN_REJECTED, surface, source)
            elif response.status_code in (302, 303) and request.user.is_staff:
                request.session[STAFF_ACTIVITY_KEY] = timezone.now().timestamp()
                _record(SecurityEvent.Kind.STAFF_SIGN_IN, surface, source, request.user.pk)
        return response

    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        if match.view_name == 'django.views.static.serve':
            return None

        now = timezone.now().timestamp()
        surface = SecurityEvent.Surface.ADMIN if match.namespace == 'admin' else SecurityEvent.Surface.STOREFRONT
        if request.user.is_authenticated and request.user.is_staff:
            last_active = request.session.get(STAFF_ACTIVITY_KEY)
            if last_active is not None and now - last_active >= settings.STAFF_IDLE_TIMEOUT_SECONDS:
                account_id = request.user.pk
                logout(request)
                _record(SecurityEvent.Kind.STAFF_IDLE_TIMEOUT, surface, _client_ip(request), account_id)
            elif request.method not in ('HEAD', 'OPTIONS'):
                request.session[STAFF_ACTIVITY_KEY] = now

        login_surface = LOGIN_SURFACES.get(match.view_name)
        if request.method == 'POST' and login_surface:
            if login_surface == SecurityEvent.Surface.STOREFRONT and request.user.is_authenticated:
                return None
            return _process_sign_in(request, login_surface, now)
        elif (
            surface == SecurityEvent.Surface.ADMIN
            and not login_surface
            and request.user.is_authenticated
            and not request.user.is_staff
            and not request.session.get('admin_access_denial_logged')
        ):
            _record(SecurityEvent.Kind.ADMIN_ACCESS_DENIED, surface, _client_ip(request), request.user.pk)
            request.session['admin_access_denial_logged'] = True
        return None
