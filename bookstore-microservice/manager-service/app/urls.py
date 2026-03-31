from django.urls import path
from .views import ManagerListCreate, ManagerDetail

urlpatterns = [
    path('managers/', ManagerListCreate.as_view(), name='manager-list-create'),
    path('managers/<int:pk>/', ManagerDetail.as_view(), name='manager-detail'),
]
