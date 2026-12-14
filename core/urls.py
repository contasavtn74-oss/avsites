from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("promocoes/", views.promotions, name="promotions"),
    path("sobre/", views.about, name="about"),
    path("contato/", views.contact, name="contact"),
]
