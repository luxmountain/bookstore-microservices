from django.urls import path
from .views import RecommendationDetail

urlpatterns = [
    path('recommendations/<int:customer_id>/', RecommendationDetail.as_view(), name='recommendation-detail'),
]
