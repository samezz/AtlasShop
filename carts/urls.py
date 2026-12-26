from django.urls import path

from . import views

app_name = 'carts'

urlpatterns = [
    path('', views.cart, name='cart'),
    path('add/<int:product_id>/', views.add_cart, name='add_cart'),
    path('increase/<int:item_id>/', views.increase_cart, name='increase_cart'),
    path('remove/<int:item_id>/', views.remove_cart, name='remove_cart'),
    path('remove-item/<int:item_id>/', views.remove_cart_item, name='remove_cart_item'),
    path('checkout/', views.checkout, name='checkout'),
    path('checkout/review/', views.checkout_review, name='checkout_review'),
]
