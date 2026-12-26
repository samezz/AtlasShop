from django.urls import path

from . import dashboard, views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', dashboard.dashboard, name='dashboard'),
    path('dashboard/orders/<str:order_number>/', dashboard.order_detail, name='order_detail'),
    path('dashboard/transactions/', dashboard.transactions, name='transactions'),
    path('dashboard/returns/', dashboard.returns, name='returns'),
    path(
        'dashboard/returns/<str:order_number>/',
        dashboard.request_return,
        name='request_return',
    ),
    path('dashboard/settings/', dashboard.settings_view, name='settings'),
    path('dashboard/selling-items/', dashboard.selling_items, name='selling_items'),
    path('dashboard/received-orders/', dashboard.received_orders, name='received_orders'),
    path('activate/<uidb64>/<token>/', views.activate, name='activate'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/<uidb64>/<token>/', views.reset_password, name='reset_password'),
]
