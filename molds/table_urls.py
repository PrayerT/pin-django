from django.urls import path
from . import table_views

urlpatterns = [
    path("", table_views.table_datatables, name="table_datatables"),
    path('create-filter/', table_views.create_filter, name="create_filter"),
    path('create-page-items/', table_views.create_page_items, name="create_page_items"),
    path('create-hide-show-items/', table_views.create_hide_show_filter, name="create_hide_show_filter"),
    path('delete-filter/<int:id>/', table_views.delete_filter, name="delete_filter"),
    path('delete/<int:id>/', table_views.delete, name="delete"),
    path('update/<int:id>/', table_views.update, name="update"),
    path('export-csv/', table_views.ExportCSVView.as_view(), name='export_csv'),
]
