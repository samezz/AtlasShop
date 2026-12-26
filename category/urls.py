from django.urls import path

from . import views

app_name = 'category'

urlpatterns = [
    path('store/', views.store, name='store'),
    path('<slug:slug>/', views.category_detail, name='detail'),
]