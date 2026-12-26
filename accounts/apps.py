from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'
    verbose_name = 'Accounts'

    def ready(self) -> None:
        from atlasshop.admin_routing import patch_admin_app_index

        patch_admin_app_index()