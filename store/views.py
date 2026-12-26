from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from category.models import Category
from .models import Product


# Display the products in the store
def store(request, category_slug=None):
    products = Product.objects.filter(is_available=True).select_related('category').order_by('-created_date')
    categories = Category.objects.all().order_by('name')

    # Get the query, category slug, min price, and max price from the request. 'q' is the query, 'category' is the category slug, 'min_price' is the minimum price, and 'max_price' is the maximum price.
    query = request.GET.get('q', '').strip()
    category_slug = (category_slug or request.GET.get('category', '')).strip()

    # If the query is not empty, filter the products by the query.
    if query:
        products = products.filter(
            Q(product_name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    # If the category slug is not empty, filter the products by the category slug.
    if category_slug:
        products = products.filter(category__slug=category_slug)

    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()

    # If the min price is not empty and is a digit, filter the products by the min price.
    if min_price.isdigit():
        products = products.filter(price__gte=int(min_price))
    # If the max price is not empty and is a digit, filter the products by the max price.
    if max_price.isdigit():
        products = products.filter(price__lte=int(max_price))

    # Create a paginator object with 9 products per page.
    paginator = Paginator(products, 9)
    # Get the page number from the request. If no page number is provided, get the first page.
    page = paginator.get_page(request.GET.get('page'))

    # Render the store template with the products, categories, active category slug, search query, min price, max price, and product count.
    return render(
        request,
        'store/store.html',
        {
            'products': page,
            'categories': categories,
            'active_category_slug': category_slug,
            'search_query': query,
            'min_price': min_price,
            'max_price': max_price,
            'product_count': paginator.count,
        },
    )


def product_detail(request, product_slug):
    product = get_object_or_404(
        Product.objects.select_related('category'),
        slug=product_slug,
        is_available=True,
    )
    return render(request, 'store/product_detail.html', {'product': product})