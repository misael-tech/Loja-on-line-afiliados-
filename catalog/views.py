from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Category, Product

PAGE_SIZE = 12

SORT_OPTIONS = {
    "recentes": ("Mais recentes", ("-created_at",)),
    "populares": ("Mais clicados", ("-click_count", "-created_at")),
    "menor-preco": ("Menor preço", ("price", "-created_at")),
    "maior-preco": ("Maior preço", ("-price", "-created_at")),
}


def active_products():
    return Product.objects.filter(is_active=True).select_related("category")


def home(request):
    context = {
        "featured": active_products().filter(is_featured=True)[:8],
        "popular": active_products().filter(click_count__gt=0).order_by("-click_count", "-created_at")[:8],
        "latest": active_products()[:12],
        "categories": Category.objects.filter(is_active=True),
    }
    return render(request, "catalog/home.html", context)


def _listing(request, category=None):
    qs = active_products()
    if category:
        qs = qs.filter(category=category)

    query = request.GET.get("q", "").strip()[:100]
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(short_description__icontains=query)
                       | Q(description__icontains=query) | Q(category__name__icontains=query))

    sort = request.GET.get("ordem", "recentes")
    if sort not in SORT_OPTIONS:
        sort = "recentes"
    qs = qs.order_by(*SORT_OPTIONS[sort][1])

    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)
    return {
        "page_obj": page,
        "products": page.object_list,
        "query": query,
        "sort": sort,
        "sort_options": [(key, label) for key, (label, _) in SORT_OPTIONS.items()],
        "category": category,
        "categories": Category.objects.filter(is_active=True),
        "querystring": params.urlencode(),
        # Páginas de busca/ordenação/paginação não devem ser indexadas (conteúdo duplicado).
        "noindex": bool(query) or sort != "recentes" or page.number > 1,
    }


def product_list(request):
    return render(request, "catalog/product_list.html", _listing(request))


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    return render(request, "catalog/product_list.html", _listing(request, category))


def product_detail(request, slug):
    product = get_object_or_404(active_products(), slug=slug)
    related = []
    if product.category_id:
        related = active_products().filter(category_id=product.category_id).exclude(pk=product.pk)[:4]
    return render(request, "catalog/product_detail.html", {"product": product, "related": related})
