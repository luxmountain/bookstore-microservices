from django.urls import path, re_path

from . import views

urlpatterns = [
    path('books/', views.book_list, name='book_list'),
    path('cart/<int:customer_id>/', views.view_cart, name='view_cart'),
    re_path(r'^api/(?P<path>.*)$', views.ApiProxyView.as_view(), name='api_proxy'),
]
