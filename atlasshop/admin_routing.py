"""Admin UX helpers (app index redirects for single-model apps)."""

from django.contrib.admin import AdminSite
from django.shortcuts import redirect
from django.urls import reverse

_PATCHED = False

# App label -> changelist URL name
_APP_INDEX_TO_CHANGELIST = {
    'accounts': 'admin:accounts_account_changelist',
    'category': 'admin:category_category_changelist',
    'store': 'admin:store_product_changelist',
}


def patch_admin_app_index() -> None:
    global _PATCHED
    if _PATCHED:
        return
    _PATCHED = True

    original_app_index = AdminSite.app_index

    def app_index(self, request, app_label, extra_context=None):
        url_name = _APP_INDEX_TO_CHANGELIST.get(app_label)
        if url_name:
            return redirect(reverse(url_name))
        return original_app_index(self, request, app_label, extra_context)

    AdminSite.app_index = app_index