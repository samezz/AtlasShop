from django.contrib.auth.forms import (
    AdminPasswordChangeForm,
    AdminUserCreationForm,
    UserChangeForm,
)

from .models import Account


class AccountChangeForm(UserChangeForm):
    class Meta:
        model = Account
        fields = '__all__'


class AccountAdminCreationForm(AdminUserCreationForm):
    class Meta:
        model = Account
        fields = ('email', 'username', 'first_name', 'last_name', 'phone_number')


class AccountAdminPasswordChangeForm(AdminPasswordChangeForm):
    class Meta:
        model = Account
        fields = ('password',)