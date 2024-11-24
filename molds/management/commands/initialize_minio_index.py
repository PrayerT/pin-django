import io
from django.core.management.base import BaseCommand
from django.utils import timezone
from minio import Minio
from drawings.models import MinioFileIndex  # 请替换为您的实际应用名
from django.conf import settings

# 初始化 MinIO 客户端
minio_client = Minio(
    settings.MINIO_ENDPOINT,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=settings.MINIO_USE_SSL
)

class Command(BaseCommand):
    help = 'Initialize MinIO files metadata index in the database'

    def handle(self, *args, **kwargs):
        bucket_name = 'drawings'
        objects = minio_client.list_objects(bucket_name, recursive=True)
        count = 0

        for obj in objects:
            # 将所有对象（包括文件夹和文件）都存储到数据库
            MinioFileIndex.objects.update_or_create(
                file_name=obj.object_name,  # 使用完整路径
                defaults={
                    'file_size': obj.size,
                    'last_modified': obj.last_modified.replace(tzinfo=timezone.utc)
                }
            )
            count += 1
            self.stdout.write(self.style.SUCCESS(f'Indexed object: {obj.object_name}'))

        self.stdout.write(self.style.SUCCESS(f'Initialized {count} objects in the index'))
