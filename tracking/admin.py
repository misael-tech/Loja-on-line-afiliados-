from django.contrib import admin

from .models import Click


@admin.register(Click)
class ClickAdmin(admin.ModelAdmin):
    """Somente leitura: serve para consultar relatórios de cliques."""

    list_display = ("created_at", "product", "referrer")
    list_filter = ("created_at", "product__platform", "product__category")
    search_fields = ("product__title",)
    date_hierarchy = "created_at"
    list_select_related = ("product",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
