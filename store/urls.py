from django.urls import path

from . import views

app_name = 'store'

urlpatterns = [
    path('', views.store, name='store'),
    # search_suggest: This url is used to search for products
    # It returns the products that match the query
    path('search/', views.search_suggest, name='search_suggest'),
    # products_by_category: This url is used to display the products by category
    # It returns the products by category
    # category_slug: The slug of the category
    # products_by_category: The view to display the products by category
    path('category/<slug:category_slug>/', views.store, name='products_by_category'),
    # product_detail: This url is used to display the product detail page
    # It returns the product detail page
    # product_slug: The slug of the product
    # product_detail: The view to display the product detail page
    path('product/<slug:product_slug>/', views.product_detail, name='product_detail'),
]