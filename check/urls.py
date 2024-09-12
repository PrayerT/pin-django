from django.urls import path
from . import views

urlpatterns = [
    path('', views.check_list, name='check_list'),
    path('<int:check_id>/', views.check_detail, name='check_detail'),
    path('create/<str:mold_set_code>/', views.check_create, name='check_create'),
]