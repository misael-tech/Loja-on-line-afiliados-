from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from core import views as core_views
from core.sitemaps import CategorySitemap, ProductSitemap, StaticSitemap

sitemaps = {"static": StaticSitemap, "products": ProductSitemap, "categories": CategorySitemap}

urlpatterns = [
    path("healthz", core_views.healthz, name="healthz"),
    path("robots.txt", core_views.robots_txt, name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("painel-admin/", admin.site.urls),
    path("", include("tracking.urls")),
    path("", include("core.urls")),
    path("", include("catalog.urls")),
]

# Em desenvolvimento, serve os uploads do disco local (em produção vão para o Supabase Storage).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
