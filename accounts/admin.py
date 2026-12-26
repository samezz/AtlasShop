from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .admin_forms import (
    AccountAdminCreationForm,
    AccountAdminPasswordChangeForm,
    AccountChangeForm,
)
from .models import Account, SecurityEvent

# Register the Account model in the admin panel.
# we use the @admin.register decorator to register the Account model in the admin panel.
@admin.register(Account)

# AccountAdmin is a custom user admin for the Account model.
class AccountAdmin(UserAdmin):
    # form is the form that is used to change the account.
    form = AccountChangeForm
    # add_form is the form that is used to add the account.
    add_form = AccountAdminCreationForm
    # change_password_form is the form that is used to change the password.
    change_password_form = AccountAdminPasswordChangeForm

    
    list_display = ('email', 'username', 'first_name', 'last_name', 'is_staff', 'is_active')
    list_display_links = ('email','username',) # links to the email and first name fields.
    list_filter = ()
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering = ('-date_joined',) # descending order of the date joined.
    filter_horizontal = ('groups', 'user_permissions') # filter the groups and user permissions.
    billing_address_fields = ('address_line_1', 'address_line_2', 'city', 'state', 'country')
    readonly_fields = ('profile_photo', *billing_address_fields, 'last_login', 'date_joined')

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Profile'), {'fields': ('profile_photo', 'first_name', 'last_name', 'username', 'phone_number')}),
        (_('Saved billing address'), {'fields': billing_address_fields}),
        (
            _('Permissions'),
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                    'is_admin',
                    'groups',
                    'user_permissions',
                ),
            },
        ),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': (
                    'email',
                    'username',
                    'first_name',
                    'last_name',
                    'phone_number',
                    'usable_password',
                    'password1',
                    'password2',
                ),
            },
        ),
    )

    @admin.display(description=_('Profile photo'))
    def profile_photo(self, account):
        if not account.profile_picture:
            return _('No profile photo')
        return format_html(
            '<img src="{}" width="64" height="64" style="object-fit: cover" alt="{}">',
            account.profile_picture.url,
            _('Customer profile photo'),
        )


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'kind', 'surface', 'ip_address', 'account_id')
    list_display_links = None
    list_filter = ('kind', 'surface')
    search_fields = ('ip_address',)

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False