from django.conf import settings
from django.contrib import auth, messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import (
    url_has_allowed_host_and_scheme,
    urlsafe_base64_decode,
    urlsafe_base64_encode,
)
from django.views.decorators.http import require_POST

from .forms import ForgotPasswordForm, LoginForm, RegistrationForm, ResetPasswordForm
from .models import Account
from .tokens import account_activation_token, account_password_reset_token


def _safe_next_url(request):
    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return reverse('home')


def _user_from_uidb64(uidb64):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        return Account.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, Account.DoesNotExist):
        return None


def _send_activation_email(request, user):
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = account_activation_token.make_token(user)
    activation_path = reverse('accounts:activate', kwargs={'uidb64': uidb64, 'token': token})
    activation_link = request.build_absolute_uri(activation_path)
    message = render_to_string(
        'accounts/activation_email.html',
        {
            'user': user,
            'activation_link': activation_link,
            'expiry_days': settings.ACCOUNT_ACTIVATION_TIMEOUT // 86400,
        },
    )
    send_mail(
        'Activate your AtlasShop account',
        message,
        None,
        [user.email],
    )


# register: This view is used to register a new user
# It returns the registration form
# request: The request object: The request object is the request object that is sent to the view
def register(request):
    # If the user is authenticated, redirect to the dashboard
    if request.user.is_authenticated:
        # Redirect to the dashboard
        return redirect('accounts:dashboard')

    # Initialize the registration form
    form = RegistrationForm(request.POST or None)
    # If the method is POST and the form is valid, save the user
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        try:
            _send_activation_email(request, user)
        except Exception:
            user.delete()
            messages.error(
                request,
                'We could not send the activation email. Please try registering again.',
            )
            return redirect('accounts:register')
        messages.success(
            request,
            'Thanks for registering. Check your email for the activation link.',
        )
        return redirect('accounts:login')

    # Render the registration form
    return render(request, 'accounts/register.html', {'form': form})


def _send_password_reset_email(request, user):
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = account_password_reset_token.make_token(user)
    reset_path = reverse('accounts:reset_password', kwargs={'uidb64': uidb64, 'token': token})
    reset_link = request.build_absolute_uri(reset_path)
    message = render_to_string(
        'accounts/password_reset_email.html',
        {
            'user': user,
            'reset_link': reset_link,
            'expiry_hours': settings.PASSWORD_RESET_TIMEOUT // 3600,
        },
    )
    send_mail(
        'Reset your AtlasShop password',
        message,
        None,
        [user.email],
    )


def forgot_password(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    form = ForgotPasswordForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = Account.objects.filter(email__iexact=form.cleaned_data['email']).first()
        if user is not None:
            try:
                _send_password_reset_email(request, user)
            except Exception:
                pass
        messages.success(
            request,
            'If an account exists for that email, we sent a password reset link.',
        )
        return redirect('accounts:login')

    return render(request, 'accounts/forgot_password.html', {'form': form})


def reset_password(request, uidb64, token):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    user = _user_from_uidb64(uidb64)
    if user is None or not account_password_reset_token.check_token(user, token):
        messages.error(request, 'This password reset link is invalid or has expired.')
        return redirect('accounts:forgot_password')

    form = ResetPasswordForm(user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user.set_password(form.cleaned_data['password1'])
        user.save(update_fields=['password'])
        messages.success(request, 'Your password has been updated. You can sign in now.')
        return redirect('accounts:login')

    return render(request, 'accounts/reset_password.html', {'form': form})


def activate(request, uidb64, token):
    user = _user_from_uidb64(uidb64)

    if user is not None and user.is_active:
        messages.info(request, 'This account is already active.')
        return redirect('accounts:login')

    if user is not None and account_activation_token.check_token(user, token):
        user.is_active = True
        user.save(update_fields=['is_active'])
        messages.success(request, 'Your account is active. You can sign in now.')
        return redirect('accounts:login')

    messages.error(request, 'This activation link is invalid or has expired.')
    return redirect('accounts:login')


# login_view: This view is used to login a user
# It returns the login form
# request: The request object: The request object is the request object that is sent to the view
def login_view(request):
    # If the user is authenticated, redirect to the dashboard
    if request.user.is_authenticated:
        # Redirect to the dashboard
        return redirect('accounts:dashboard')

    # Initialize the login form
    form = LoginForm(request, data=request.POST or None)
    next_url = _safe_next_url(request)
    # If the method is POST and the form is valid, login the user
    if request.method == 'POST' and form.is_valid():
        auth.login(request, form.user)
        messages.success(request, f'Hello, {form.user.first_name}!')
        return redirect(next_url)

    # Render the login form
    return render(request, 'accounts/login.html', {'form': form, 'next': next_url if next_url != reverse('home') else ''})


# logout_view: This view is used to logout a user
# It returns the logout form
# request: The request object: The request object is the request object that is sent to the view
@require_POST
def logout_view(request):
    # Logout the user
    auth.logout(request)
    # Add a success message
    messages.info(request, 'You have been signed out.')
    return redirect('home')

# dashboard: This view is used to display the dashboard
# It returns the dashboard
# request: The request object: The request object is the request object that is sent to the view
@login_required(login_url='accounts:login')
def dashboard(request):
    # Render the dashboard
    return render(request, 'accounts/dashboard.html')
