from io import BytesIO
from uuid import uuid4

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from PIL import Image, ImageOps

from .models import Account

# RegistrationForm: This class is used to register a user
class RegistrationForm(forms.ModelForm):
    # password1: The password of the user
    password1 = forms.CharField(
        label='Password',
        error_messages={'required': 'Password is required.'},
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password', 'autocomplete': 'new-password'}),
    )
    password2 = forms.CharField(
        # label: The label of the password
        # widget: The widget of the password
        label='Confirm password',
        error_messages={'required': 'Please confirm your password.'},
        # widget: The widget of the password
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password', 'autocomplete': 'new-password'}),
    )


    class Meta:
        # model: The model of the user
        model = Account
        # fields: The fields of the user
        fields = ['first_name', 'last_name', 'username', 'email', 'phone_number']
        # widgets: The widgets of the user
        widgets = {
            # first_name: The first name of the user
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
            # last_name: The last name of the user
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email', 'autocomplete': 'email'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone (optional)', 'autocomplete': 'tel'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].error_messages['required'] = 'First name is required.'
        self.fields['last_name'].error_messages['required'] = 'Last name is required.'
        self.fields['username'].error_messages['required'] = 'Username is required.'
        self.fields['email'].error_messages['required'] = 'Email is required.'
        self.fields['email'].error_messages['invalid'] = 'Please enter a valid email address.'

    # clean_email: This method is used to clean the email of the user, if the email already exists, raise an error
    def clean_email(self):
        # email: The email of the user
        email = self.cleaned_data['email'].lower()
        # If the email already exists, raise an error
        if Account.objects.filter(email__iexact=email).exists():
            # Raise an error
            raise forms.ValidationError('An account with this email already exists.')
        # Return the email
        return email

    # clean_username: This method is used to clean the username of the user, if the username already exists, raise an error
    def clean_username(self):
        # username: The username of the user
        username = self.cleaned_data['username']
        # If the username already exists, raise an error
        if Account.objects.filter(username__iexact=username).exists():
            # Raise an error
            raise forms.ValidationError('This username is taken.')
        # Return the username
        return username

    # clean: This method is used to clean the password of the user, if the password does not match, raise an error

    def clean(self):
        # cleaned: The cleaned data of the user, it is a dictionary of the cleaned data,
        cleaned = super().clean()
        # p1: The password of the user
        p1 = cleaned.get('password1')
        # p2: The password of the user
        p2 = cleaned.get('password2')
        # If the password does not match, raise an error
        if p1 and p2 and p1 != p2:
            # Raise an error
            self.add_error('password2', 'Passwords do not match.')
        # If the password is valid, validate the password
        if p1:
            user = Account(
                email=cleaned.get('email') or '',
                username=cleaned.get('username') or '',
                first_name=cleaned.get('first_name') or '',
                last_name=cleaned.get('last_name') or '',
            )
            try:
                validate_password(p1, user=user)
            except ValidationError as exc:
                self.add_error('password1', exc)
        return cleaned

    # save: This method is used to save the user
    def save(self, commit=True):
        # user: The user of the user
        user = super().save(commit=False)
        # Set the password for the user
        user.set_password(self.cleaned_data['password1'])
        user.is_active = False
        # If the commit is True, save the user
        if commit:
            # Save the user
            user.save()
        # Return the user
        return user


# LoginForm: This class is used to login a user
class LoginForm(forms.Form):
    # email: The email of the user
    email = forms.EmailField(
        error_messages={
            'required': 'Email is required.',
            'invalid': 'Please enter a valid email address.',
        },
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email', 'autofocus': True, 'autocomplete': 'email'}),
    )
    # password: The password of the user
    password = forms.CharField(
        error_messages={'required': 'Password is required.'},
        # widget: The widget of the password
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password', 'autocomplete': 'current-password'}),
    )

    # __init__: This method is used to initialize the login form
    def __init__(self, request=None, *args, **kwargs):
        # request: The request of the user
        self.request = request
        # user: The user of the user
        self.user = None
        # Initialize the login form
        super().__init__(*args, **kwargs)

    # clean: This method is used to clean the login form
    def clean(self):
        # cleaned: The cleaned data of the user, it is a dictionary of the cleaned data,
        cleaned = super().clean()
        # email: The email of the user
        email = cleaned.get('email')
        # password: The password of the user
        password = cleaned.get('password')
        # If the email and password are provided, authenticate the user
        if email and password:
            account = Account.objects.filter(email__iexact=email).first()
            if account and account.check_password(password) and not account.is_active:
                raise forms.ValidationError(
                    'Please activate your account using the link we sent to your email.'
                )
            # Authenticate the user
            self.user = authenticate(self.request, username=email, password=password)
            # If the user is None, raise an error
            if self.user is None:
                # Raise an error
                raise forms.ValidationError('Invalid email or password.')
        # Return the cleaned data: It is a dictionary of the cleaned data, which is used to validate the form
        return cleaned


class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(
        error_messages={
            'required': 'Email is required.',
            'invalid': 'Please enter a valid email address.',
        },
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email',
            'autofocus': True,
            'autocomplete': 'email',
        }),
    )


class ResetPasswordForm(forms.Form):
    password1 = forms.CharField(
        label='New password',
        error_messages={'required': 'Password is required.'},
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'New password',
            'autocomplete': 'new-password',
        }),
    )
    password2 = forms.CharField(
        label='Confirm password',
        error_messages={'required': 'Please confirm your password.'},
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm password',
            'autocomplete': 'new-password',
        }),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get('password1')
        password2 = cleaned.get('password2')
        if password1 and password2 and password1 != password2:
            self.add_error('password2', 'Passwords do not match.')
        if password1:
            try:
                validate_password(password1, user=self.user)
            except ValidationError as exc:
                self.add_error('password1', exc)
        return cleaned


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Account
        fields = (
            'first_name', 'last_name', 'username', 'phone_number', 'profile_picture',
            'address_line_1', 'address_line_2', 'city', 'state', 'country',
        )
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone (optional)', 'autocomplete': 'tel'}),
            'profile_picture': forms.ClearableFileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}),
            'address_line_1': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'address-line1'}),
            'address_line_2': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'address-line2'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'address-level2'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'address-level1'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'country-name'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].error_messages['required'] = 'First name is required.'
        self.fields['last_name'].error_messages['required'] = 'Last name is required.'
        self.fields['username'].error_messages['required'] = 'Username is required.'

    def clean_profile_picture(self):
        picture = self.cleaned_data['profile_picture']
        if not isinstance(picture, UploadedFile):
            return picture
        if picture.size > 5 * 1024 * 1024:
            raise ValidationError('Choose a picture no larger than 5 MB.')

        # Publish only a re-encoded image, not the original uploaded file or its metadata.
        try:
            with Image.open(picture) as source, BytesIO() as output:
                if source.format not in {'JPEG', 'PNG', 'WEBP'}:
                    raise ValidationError('Choose a JPEG, PNG, or WebP picture.')
                if source.width * source.height > 16_000_000:
                    raise ValidationError('Choose a picture under 16 megapixels.')
                avatar = ImageOps.exif_transpose(source)
                avatar.thumbnail((512, 512))
                avatar = avatar.convert('RGBA')
                avatar.info.clear()
                avatar.save(output, format='PNG')
                return ContentFile(output.getvalue(), name=f'{uuid4().hex}.png')
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise ValidationError('This picture could not be opened.') from exc

    def clean_username(self):
        username = self.cleaned_data['username']
        exists = Account.objects.filter(username__iexact=username).exclude(pk=self.instance.pk).exists()
        if exists:
            raise forms.ValidationError('This username is taken.')
        return username


class AccountPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        old_password_attrs = self.fields['old_password'].widget.attrs
        # On Settings, autofocus would scroll past the profile section.
        old_password_attrs.pop('autofocus', None)
        old_password_attrs.update({
            'class': 'form-control',
            'placeholder': 'Current password',
            'autocomplete': 'current-password',
        })
        self.fields['new_password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'New password',
            'autocomplete': 'new-password',
        })
        self.fields['new_password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm new password',
            'autocomplete': 'new-password',
        })


class ReturnRequestForm(forms.Form):
    reason = forms.CharField(
        label='Reason',
        max_length=500,
        error_messages={'required': 'Please tell us why you want to return this order.'},
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Describe the issue with this order',
            'rows': 3,
        }),
    )