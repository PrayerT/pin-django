from django.contrib import admin
from django.urls import path, include

handler404 = 'molds.views.error_404'
handler500 = 'molds.views.error_500'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('molds/', include('molds.urls')),
    path('accounts/', include('molds.urls')),
    path('tables/', include('molds.table_urls')),
    path("users/", include("users.urls")),
]
