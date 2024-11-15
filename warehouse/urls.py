from django.urls import path
from . import views

urlpatterns = [
    # 入库操作的URL
    path('inbound/', views.inbound_view, name='inbound'),

    # 出库操作的URL
    path('outbound/', views.outbound_view, name='outbound'),

    # 显示可并库组合的URL
    path('merge-options/', views.show_merge_combinations, name='merge_options'),

    # 确认并库操作的URL
    path('confirm-merge/', views.confirm_merge, name='confirm_merge'),

    # 整理库存操作的URL
    path('organize/', views.organize_shelves, name='organize'),

    # 模糊查询产品信息的URL
    path('search-products/',views.search_products_by_number_fragment, name='search-products'),

    path('shelf-management/', views.shelf_management, name='shelf_management'),
    path('inventory/dashboard/', views.inventory_dashboard, name='inventory_dashboard'),
]