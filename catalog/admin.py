from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "order", "is_active")
    list_editable = ("order", "is_active")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("thumb", "title", "category", "platform", "price", "is_active", "is_featured", "click_count")
    list_display_links = ("thumb", "title")
    list_editable = ("is_active", "is_featured")
    list_filter = ("is_active", "is_featured", "platform", "category")
    search_fields = ("title", "short_description", "store_name")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("click_count", "created_at", "updated_at")
    list_per_page = 30
    fieldsets = (
        ("Produto", {"fields": ("title", "slug", "category", "short_description", "description", "image")}),
        ("Link de afiliado", {"fields": ("platform", "store_name", "affiliate_url")}),
        ("Preço", {"fields": ("price", "old_price")}),
        ("Exibição", {"fields": ("is_active", "is_featured")}),
        ("Métricas", {"fields": ("click_count", "created_at", "updated_at")}),
    )

    @admin.display(description="Imagem")
    def thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:48px;width:48px;object-fit:cover;border-radius:6px">',
                               obj.image.url)
        return "—"
