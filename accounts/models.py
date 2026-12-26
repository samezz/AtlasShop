from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

# MyAccountManager: This class is used to create a user
# It returns the user first_name, last_name, username, email, password, phone_number

class MyAccountManager(BaseUserManager):
    # create_user: This method is used to create a user
    def create_user(self, first_name, last_name, username, email, password=None, phone_number=''):
        # If the email is not provided, raise an error
        if not email:
            raise ValueError('User must have an email address')
        # If the username is not provided, raise an error
        if not username:
            # Raise an error
            raise ValueError('User must have a username')

        # Create a user
        user = self.model(
            # Normalize the email: Normalize the email to lowercase 
            email=self.normalize_email(email),
            # username: The username of the user
            username=username,
            # first_name: The first name of the user
            first_name=first_name,
            # last_name: The last name of the user
            last_name=last_name,
            # phone_number: The phone number of the user
            phone_number=phone_number,
        )
        # Set the password for the user
        user.set_password(password)
        # Save the user
        user.save(using=self._db)
        return user

# create_superuser: This method is used to create a superuser
    def create_superuser(self, first_name, last_name, email, username, password):
        # Create a superuser    
        user = self.create_user(first_name, last_name, email, username, password)
        # Set the user to be an admin
        user.is_admin = True
        # Set the user to be a staff
        user.is_staff = True
        # Set the user to be a superuser
        user.is_superuser = True
        # Save the superuser
        user.save(using=self._db)
        return user

# Account: This class is used to create a user
class Account(AbstractBaseUser, PermissionsMixin):
    # Meta: This class is used to create a user
    # It returns the user
    # verbose_name: The verbose name of the user
    # verbose_name_plural: The verbose name plural of the user
    class Meta:
        verbose_name = 'account'
        verbose_name_plural = 'accounts'

    # first_name: The first name of the user
    first_name = models.CharField(max_length=50)
    # last_name: The last name of the user
    last_name = models.CharField(max_length=50)
    # username: The username of the user
    username = models.CharField(max_length=50, unique=True)
    # email: The email of the user
    email = models.EmailField(max_length=100, unique=True)
    # phone_number: The phone number of the user
    phone_number = models.CharField(max_length=50, blank=True)
    # date_joined: The date joined of the user
    date_joined = models.DateTimeField(auto_now_add=True)
    # last_login: The last login of the user
    last_login = models.DateTimeField(blank=True, null=True)
    # is_admin: The is admin of the user
    is_admin = models.BooleanField(default=False)
    # is_staff: The is staff of the user
    is_staff = models.BooleanField(default=False)
    # is_active: The is active of the user
    is_active = models.BooleanField(default=True)
    # is_superuser: The is superuser of the user
    is_superuser = models.BooleanField(default=False)

    # USERNAME_FIELD: The username field of the user
    USERNAME_FIELD = 'email'
    # REQUIRED_FIELDS: The required fields of the user
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    # objects: The objects of the user
    objects = MyAccountManager()
    # get_full_name: The get full name of the user
    # It returns the full name of the user
    # first_name: The first name of the user
    # last_name: The last name of the user

 
# get_full_name: This method is used to get the full name of the user
    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

# get_short_name: This method is used to get the short name of the user
    def get_short_name(self):
        return self.first_name

# __str__: This method is used to return the string representation of the user
    def __str__(self):
        return self.get_full_name() or self.email