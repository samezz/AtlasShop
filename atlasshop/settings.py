import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path):
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.partition('=')
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        os.environ.setdefault(key, value)


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


_load_dotenv(BASE_DIR / '.env')


SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '').strip()
if not SECRET_KEY:
    raise ImproperlyConfigured('Set DJANGO_SECRET_KEY in the environment or local .env file.')

DEBUG = _env_bool('DJANGO_DEBUG')
ALLOWED_HOSTS = [
    host.strip() for host in os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',') if host.strip()
]

SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
# Apply HSTS to this host without assuming every subdomain uses HTTPS.
SECURE_HSTS_SECONDS = 0 if DEBUG else 3600
X_FRAME_OPTIONS = 'DENY'

if _env_bool('DJANGO_TRUST_PROXY_HTTPS_HEADER'):
    # Enable only when a trusted proxy strips and replaces this header.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

STAFF_IDLE_TIMEOUT_SECONDS = int(os.environ.get('DJANGO_STAFF_IDLE_TIMEOUT_SECONDS', '900'))
if STAFF_IDLE_TIMEOUT_SECONDS < 1:
    raise ImproperlyConfigured('DJANGO_STAFF_IDLE_TIMEOUT_SECONDS must be positive.')
TRUSTED_LOGIN_PROXY_IPS = [
    ip.strip() for ip in os.environ.get('DJANGO_TRUSTED_LOGIN_PROXY_IPS', '').split(',') if ip.strip()
]


# Application definition

INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'category',
    'accounts.apps.AccountsConfig',
    'store',
    'carts',
    'orders.apps.OrdersConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'accounts.security.AccountSecurityMiddleware',
]

ROOT_URLCONF = 'atlasshop.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [ 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'category.context_processors.navbar_categories',
                'carts.context_processors.cart_counter',
            ],
        },
    },
]

WSGI_APPLICATION = 'atlasshop.wsgi.application'

# we need to tell Django to use our custom account model instead of the default user model.
# we do this by adding the following code to the settings.py file:

AUTH_USER_MODEL = 'accounts.Account'

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'home'


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/


# What is this code: It is used to serve static files like CSS, JavaScript, and images.
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / 'atlasshop' / 'static',
]

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# Jazzmin settings: This is the settings for the Jazzmin admin panel.
JAZZMIN_SETTINGS = {
    'site_title': 'AtlasShop Admin',
    'site_header': 'AtlasShop',
    'site_brand': 'AtlasShop',
    'site_logo': 'images/atlasshop-wordmark-dark.png',
    'login_logo': 'images/atlasshop-wordmark.png',
    'site_logo_classes': 'atlasshop-brand-wordmark',
    'site_icon': 'images/atlasshop-icon.jpg',
    'welcome_sign': 'Welcome to AtlasShop administration',
    'copyright': 'AtlasShop',
    'topmenu_links': [
        {'name': 'Homepage', 'url': '/', 'new_window': True},
        {'name': 'Accounts', 'url': 'admin:accounts_account_changelist'},
    ],
    'usermenu_links': [
        {'name': 'View homepage', 'url': '/', 'new_window': True},
    ],
    'show_sidebar': True,
    'navigation_expanded': True,
    'order_with_respect_to': ['category', 'store', 'carts', 'orders', 'accounts'],
    'icons': {
        'accounts': 'fas fa-users-cog',
        'accounts.Account': 'fas fa-user',
        'category': 'fas fa-store',
        'category.Category': 'fas fa-tags',
        'store': 'fas fa-shopping-bag',
        'store.Product': 'fas fa-box',
        'store.Variation': 'fas fa-sliders-h',
        'carts': 'fas fa-shopping-cart',
        'carts.Cart': 'fas fa-shopping-cart',
        'carts.CartItem': 'fas fa-cart-plus',
        'orders': 'fas fa-receipt',
        'orders.Order': 'fas fa-file-invoice',
        'orders.OrderProduct': 'fas fa-box-open',
        'orders.Payment': 'fas fa-credit-card',
    },
    'default_icon_parents': 'fas fa-chevron-circle-right',
    'default_icon_children': 'far fa-circle',
    'changeform_format': 'horizontal_tabs',
    'changeform_format_overrides': {
        'category.category': 'collapsible',
    },
    # Use Django's regular related-object popups instead of iframe modals.
    'related_modal_active': False,
    'custom_css': 'css/jazzmin-custom.css',
    'custom_js': 'js/jazzmin-custom.js',
}

JAZZMIN_UI_TWEAKS = {
    'primary': 'indigo',
    'navbar': 'text-bg-indigo',
    'navbar_theme': 'dark',
    'navbar_fixed': True,
    'sidebar': 'bg-body-secondary',
    'sidebar_theme': 'dark',
    'sidebar_nav_child_indent': True,
    'actions_sticky_top': True,
    'message_toasts': True,
    'theme': 'flatly',
}

# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

_email_host_user = os.environ.get('EMAIL_HOST_USER', '')
_email_host_password = os.environ.get('EMAIL_HOST_PASSWORD', '')

if not DEBUG or (_email_host_user and _email_host_password):
    MAILERS = {
        'default': {
            'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
            'OPTIONS': {
                'host': os.environ.get('EMAIL_HOST', 'smtp.gmail.com' if _email_host_user else 'localhost'),
                'port': int(os.environ.get('EMAIL_PORT', '587')),
                'username': _email_host_user,
                'password': _email_host_password,
                'use_tls': _env_bool('EMAIL_USE_TLS', True),
            },
        },
    }
else:
    MAILERS = {
        'default': {
            'BACKEND': 'django.core.mail.backends.console.EmailBackend',
        },
    }

DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', _email_host_user or 'AtlasShop <noreply@localhost>')
ACCOUNT_ACTIVATION_TIMEOUT = 60 * 60 * 24 * 3
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24

STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY', '')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')
