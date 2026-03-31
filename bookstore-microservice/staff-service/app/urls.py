from django.urls import path
from .views import StaffListCreate, StaffDetail

urlpatterns = [
    path('staff/', StaffListCreate.as_view(), name='staff-list-create'),
    path('staff/<int:pk>/', StaffDetail.as_view(), name='staff-detail'),
]
