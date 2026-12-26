from django.urls import path

from . import views

app_name = 'orders'

urlpatterns = [
    path('complete/', views.order_complete, name='complete'),
    path('cancel/', views.order_cancel, name='cancel'),
    path('invoice/<str:order_number>/', views.order_invoice, name='invoice'),
    path('stripe/webhook/', views.stripe_webhook, name='stripe_webhook'),
]
