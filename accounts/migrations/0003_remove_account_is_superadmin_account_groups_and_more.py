from django.db import migrations, models


def copy_superadmin_to_superuser(apps, schema_editor):
    Account = apps.get_model('accounts', 'Account')
    for account in Account.objects.filter(is_superadmin=True):
        account.is_superuser = True
        account.save(update_fields=['is_superuser'])


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_alter_account_last_login_alter_account_phone_number'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.AddField(
            model_name='account',
            name='is_superuser',
            field=models.BooleanField(
                default=False,
                help_text='Designates that this user has all permissions without explicitly assigning them.',
                verbose_name='superuser status',
            ),
        ),
        migrations.RunPython(copy_superadmin_to_superuser, migrations.RunPython.noop),
        migrations.AddField(
            model_name='account',
            name='groups',
            field=models.ManyToManyField(
                blank=True,
                help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.',
                related_name='user_set',
                related_query_name='user',
                to='auth.group',
                verbose_name='groups',
            ),
        ),
        migrations.AddField(
            model_name='account',
            name='user_permissions',
            field=models.ManyToManyField(
                blank=True,
                help_text='Specific permissions for this user.',
                related_name='user_set',
                related_query_name='user',
                to='auth.permission',
                verbose_name='user permissions',
            ),
        ),
        migrations.RemoveField(
            model_name='account',
            name='is_superadmin',
        ),
    ]