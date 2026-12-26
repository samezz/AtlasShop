# AtlasShop

## Local configuration

In an activated Python virtual environment, install dependencies with `python -m pip install -r atlasshop/requirements.txt`. Copy `.env.example` to `.env` if you don't already have one. Generate a unique key locally with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` and set it as `DJANGO_SECRET_KEY` in `.env`. Keep `DJANGO_DEBUG=true` for localhost development.

Run `python manage.py migrate`, then `python manage.py runserver`. To try the store with sample data, run `python manage.py load_products` and optionally `python manage.py seed_reviews`. These commands are for development; rerunning the product loader won't overwrite existing products or inventory.

Run the test suite with `python manage.py test`. The local SQLite database and new uploads under `media/` are ignored by Git. Keep any backups containing customer data private.

## Production configuration

- Set a separate `DJANGO_SECRET_KEY` in your host's secret store, set `DJANGO_DEBUG=false`, and set `DJANGO_ALLOWED_HOSTS` to a comma-separated list of your real domain names.
- Configure HTTPS. Set `DJANGO_TRUST_PROXY_HTTPS_HEADER=true` only if a trusted reverse proxy strips incoming `X-Forwarded-Proto` and replaces it with the actual protocol. HSTS covers the store's host; decide on subdomain coverage and browser preloading after verifying HTTPS for every subdomain.
- Configure SMTP and a valid `DEFAULT_FROM_EMAIL` for account and order emails. Set the payment credentials only in the environment.
- Run `python manage.py check --deploy` with the production environment before starting the site.

The old Django key and SQLite database were committed previously. Don't reuse that key. Removing the database from the current revision doesn't remove older copies; if those copies contain real customer data, review repository access and coordinate any history cleanup separately.

## Admin security

- Staff sessions expire after 15 minutes without an authenticated page request or action. The next request requires a new sign-in for protected pages. Set `DJANGO_STAFF_IDLE_TIMEOUT_SECONDS` to adjust the timeout. Customer sessions keep their normal behavior.
- Admin and storefront sign-in share a limit of 10 submissions per source IP per five-minute window, so the storefront cannot bypass the admin limit. By default the app uses the direct peer IP. If it runs behind a reverse proxy, set `DJANGO_TRUSTED_LOGIN_PROXY_IPS` to the exact proxy IPs only if those proxies overwrite `X-Forwarded-For` with a single verified client IP. Otherwise users behind the proxy share one limit. Use upstream rate limiting as well when exposing Admin to the internet.
- Superusers can view **Admin → Accounts → Security events**. Events record rejected sign-ins, rate limits, denied access by signed-in non-staff accounts, staff sign-ins, and idle timeouts. They store the source IP and, where available, the authenticated account ID. They never store submitted passwords, usernames, or session tokens. Rejections are signals to investigate, not proof of an attack.
- Schedule `python manage.py prune_security_events` daily to remove security events older than 30 days and old sign-in counters. Use `--days` to set the event retention period.
