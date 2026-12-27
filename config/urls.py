from django.contrib import admin
from django.urls import path

from core import views as core_views

urlpatterns = [
    path("healthz", core_views.healthz, name="healthz"),
    path("painel-admin/", admin.site.urls),
]
