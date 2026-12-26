from .models import Category


def navbar_categories(request):
    active_slug = None
    match = getattr(request, 'resolver_match', None)
    if match and match.app_name == 'category' and match.url_name == 'detail':
        active_slug = match.kwargs.get('slug')
    elif match and match.app_name == 'store' and match.url_name == 'store':
        active_slug = match.kwargs.get('category_slug') or request.GET.get('category', '').strip() or None
    return {
        'nav_categories': Category.objects.all(),
        'active_category_slug': active_slug,
    }