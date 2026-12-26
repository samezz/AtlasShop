from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from .admin_forms import (
    AccountAdminCreationForm,
    AccountAdminPasswordChangeForm,
    AccountChangeForm,
)
from .models import Account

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
    readonly_fields = ('last_login', 'date_joined') # readonly fields are the fields that are not editable.

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal info'), {'fields': ('first_name', 'last_name', 'username', 'phone_number')}),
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