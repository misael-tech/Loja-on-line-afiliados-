from django.urls import path

from . import views

app_name = "tracking"

urlpatterns = [
    path("ir/<slug:slug>/", views.go, name="go"),
]
