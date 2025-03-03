from django.contrib import admin
from django.urls import path, include
from molds import views

handler404 = 'molds.views.error_404'
handler500 = 'molds.views.error_500'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    # path('admin/', admin.site.urls),
    path('molds/', include('molds.urls')),
    path('accounts/', include('molds.urls')),
    path('tables/', include('molds.table_urls')),
    path("users/", include("users.urls")),
    path('check/', include('check.urls')),
    path('warehouse/', include('warehouse.urls')),
    path('drawings/', include('drawings.urls')),
    # path('plate/', include('plate.urls')),
]
