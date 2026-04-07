from django.urls import path
from .views import ManagerListCreate, ManagerDetail, ManagerLogin

urlpatterns = [
    path('managers/', ManagerListCreate.as_view(), name='manager-list-create'),
    path('managers/login/', ManagerLogin.as_view(), name='manager-login'),
    path('managers/<int:pk>/', ManagerDetail.as_view(), name='manager-detail'),
]
