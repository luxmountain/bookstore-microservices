from django.urls import path
from .views import CatalogListCreate, CatalogDetail

urlpatterns = [
    path('catalogs/', CatalogListCreate.as_view(), name='catalog-list-create'),
    path('catalogs/<int:pk>/', CatalogDetail.as_view(), name='catalog-detail'),
]
