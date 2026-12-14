"""Rotas do painel – todas ficam dentro da URL secreta definida em ADMIN_URL."""
from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("entrar/", views.login_view, name="login"),
    path("sair/", views.logout_view, name="logout"),
    path("senha/", views.password_change, name="password"),
    path("", views.index, name="index"),
    path("perfumes/", views.product_list, name="products"),
    path("perfumes/novo/", views.product_form, name="product_add"),
    path("perfumes/<int:pk>/", views.product_form, name="product_edit"),
    path("perfumes/<int:pk>/remover/", views.product_delete, name="product_delete"),
    path("perfumes/<int:pk>/alternar/<str:field>/", views.product_toggle, name="product_toggle"),
    path("perfumes/<int:pk>/promocao/", views.product_promo, name="product_promo"),
    path("fotos/<int:pk>/principal/", views.image_make_main, name="image_main"),
    path("configuracoes/", views.site_settings, name="settings"),
    path("<str:kind>/", views.crud_list, name="crud_list"),
    path("<str:kind>/<int:pk>/", views.crud_edit, name="crud_edit"),
    path("<str:kind>/<int:pk>/remover/", views.crud_delete, name="crud_delete"),
]
