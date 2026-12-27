from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("sobre/", views.StaticPage.as_view(template_name="core/about.html"), name="about"),
    path("aviso-de-afiliados/", views.StaticPage.as_view(template_name="core/affiliate_notice.html"),
         name="affiliate_notice"),
    path("privacidade/", views.StaticPage.as_view(template_name="core/privacy.html"), name="privacy"),
]
