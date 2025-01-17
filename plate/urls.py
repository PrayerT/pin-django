from django.urls import path
from . import views

urlpatterns = [
    path('production/', views.kanban_view, name='kanban_view'),
    path('production/save-changes/', views.save_product_changes, name='save_product_changes'),
    path('production/load-boards/', views.load_product_boards, name='load_product_boards'),
    path('mold/', views.mold_view, name='mold_view'),
    path('mold/save-changes/', views.save_mold_changes, name='save_mold_changes'),
    path('mold/load-boards/', views.load_mold_boards, name='load_mold_boards'),
    path('moldset_info/', views.moldset_info, name='moldset_info'),
]
