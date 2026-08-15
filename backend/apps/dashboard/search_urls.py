from django.urls import path

from . import search_views as views

app_name = "search"

urlpatterns = [
    path("", views.GlobalSearchView.as_view(), name="global"),
]
