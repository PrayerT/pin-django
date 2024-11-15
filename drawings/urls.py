from django.urls import path
from .views import *

urlpatterns = [
    path('upload-drawing/', drawing_upload_view, name='drawing_upload'),
    path('upload-drawing/file-upload/', file_upload, name='file_upload'),
    path('upload-drawing/store-files/', store_files, name='store_files'),
    path('upload-drawing/get-progress/', get_progress, name='get_progress'),  # 新增进度查询 URL
    path('drawings-download/', drawings_download_view, name='drawings_download'),
    path('drawings-download/search-files/', search_files, name='search_files'),
    path('drawings-download/download-file/', download_file, name='download_file'),
]
