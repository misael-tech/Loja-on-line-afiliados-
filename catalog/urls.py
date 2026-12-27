from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.home, name="home"),
    path("produtos/", views.product_list, name="list"),
    path("categoria/<slug:slug>/", views.category_detail, name="category"),
    path("produto/<slug:slug>/", views.product_detail, name="detail"),
]
