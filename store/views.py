from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from category.models import Category
from orders.models import Order, OrderProduct

from .forms import ProductReviewForm
from .models import Product, ProductReview


# Display the products in the store
def store(request, category_slug=None):
    products = (
        Product.objects.filter(is_available=True).with_review_stats()
        .select_related('category').order_by('-created_date')
    )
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

# search_suggest: This view is used to search for products
# It returns the products that match the query
def search_suggest(request):
    # Get the query from the request
    query = request.GET.get('q', '').strip()
    # Initialize the results list
    results = []
    # If the query is not empty, filter the products by the query
    if query:
        # Filter the products by the query
        products = (
            Product.objects.filter(is_available=True)
            .filter(
                # Filter the products by the product name, description, and category name
                # Q is a query object that is used to filter the products by the query
                # icontains is a case-insensitive contains search
                # | = OR is used to combine the filters: product name or description or category name
                Q(product_name__icontains=query)
                # Filter the products by the description
                | Q(description__icontains=query)
                # Filter the products by the category name
                | Q(category__name__icontains=query)
            )
            .select_related('category')
            .order_by('product_name')[:8]
        )
        # loop through the products and add the products to the results list
        for product in products:
            # Add the product to the results list
            results.append(
                {
                    # Add the product name to the results list
                    'name': product.product_name,
                    # Add the category name to the results list
                    'category': product.category.name,
                    # Add the price to the results list
                    'price': product.price,
                    # Add the url to the results list
                    'url': reverse('store:product_detail', args=[product.slug]),
                    # Add the image to the results list
                    'image': product.images.url if product.images else '',
                }
            )
    # Return the results as a JSON response: {'query': query, 'results': results}
    return JsonResponse({'query': query, 'results': results})

def _can_review(product, user):
    return (
        OrderProduct.objects.filter(
            product=product, ordered=True, order__user=user, order__is_ordered=True,
        )
        .exclude(order__status__in=Order.STATUSES_WITHOUT_STOCK)
        .filter(
            Q(order__status=Order.STATUS_DELIVERED)
            | Q(order__payment__payment_method='stripe', order__payment__status='Completed')
        )
        .exists()
    )


@require_http_methods(['GET', 'HEAD', 'POST'])
def product_detail(request, product_slug):
    product = get_object_or_404(
        Product.objects.select_related('category').with_review_stats(),
        slug=product_slug,
        is_available=True,
    )
    reviews_url = f'{request.path}#reviews'
    can_review = request.user.is_authenticated and _can_review(product, request.user)
    review_form = None
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect_to_login(reviews_url, reverse('accounts:login'))
        if not can_review:
            return HttpResponseForbidden('Only verified buyers of this product can leave a review.')

        review_form = ProductReviewForm(request.POST)
        if review_form.is_valid():
            review, created = product.reviews.get_or_create(
                user=request.user, defaults=review_form.cleaned_data,
            )
            updated = 0
            if not created:
                updated = product.reviews.filter(pk=review.pk).exclude(**review_form.cleaned_data).update(
                    **review_form.cleaned_data,
                    status=ProductReview.Status.PENDING,
                    updated_at=timezone.now(),
                )
            if created or updated:
                messages.success(request, 'Your review was submitted for approval.')
            else:
                messages.info(request, 'No changes were made to your review.')
            return redirect(reviews_url)

    own_review = product.reviews.filter(user=request.user).first() if request.user.is_authenticated else None
    if can_review and review_form is None:
        initial = {'rating': own_review.rating, 'comment': own_review.comment} if own_review else None
        review_form = ProductReviewForm(initial=initial)

    published_reviews = product.reviews.filter(status=ProductReview.Status.PUBLISHED).select_related('user')
    reviews = Paginator(published_reviews, 10).get_page(request.GET.get('review_page'))
    gallery_images = [photo.image for photo in product.gallery_images.all() if photo.image]
    if product.images:
        gallery_images.insert(0, product.images)

    return render(
        request,
        'store/product_detail.html',
        {
            'product': product,
            'gallery_images': gallery_images,
            'reviews': reviews,
            'reviews_url': reviews_url,
            'review_form': review_form,
            'own_review': own_review,
        },
        status=400 if request.method == 'POST' else 200,
    )