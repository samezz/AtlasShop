from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-6o-^v&*o+tl0n8s1_hp_)*b245shwqmopclh!c*yzy6-!g=2zd'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = []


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
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

X_FRAME_OPTIONS = 'SAMEORIGIN'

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
    'side_menu': [
        {'model': 'category.Category', 'name': 'Categories', 'icon': 'fas fa-tags'},
        {'model': 'store.Product', 'name': 'Products', 'icon': 'fas fa-box'},
        {'model': 'accounts.Account', 'name': 'Accounts', 'icon': 'fas fa-user'},
    ],
    'order_with_respect_to': ['category', 'store', 'accounts'],
    'icons': {
        'accounts': 'fas fa-users-cog',
        'accounts.Account': 'fas fa-user',
        'category': 'fas fa-store',
        'category.Category': 'fas fa-tags',
        'store': 'fas fa-shopping-bag',
        'store.Product': 'fas fa-box',
    },
    'default_icon_parents': 'fas fa-chevron-circle-right',
    'default_icon_children': 'far fa-circle',
    'changeform_format': 'horizontal_tabs',
    'changeform_format_overrides': {
        'category.category': 'collapsible',
    },
    'related_modal_active': True,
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

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}
