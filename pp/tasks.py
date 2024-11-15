from celery import shared_task
from zipfile import ZipFile
import io
import os
from django.conf import settings
from minio import Minio

minio_client = Minio(
    settings.MINIO_ENDPOINT,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=settings.MINIO_USE_SSL
)

@shared_task
def process_zip_file(file_path):
    try:
        with ZipFile(file_path, 'r') as zip_ref:
            for file_name in zip_ref.namelist():
                file_data = zip_ref.read(file_name)
                minio_client.put_object(
                    "drawings",
                    file_name,
                    data=io.BytesIO(file_data),
                    length=len(file_data)
                )
        return f"Successfully processed and uploaded {file_path}"
    except Exception as e:
        return f"Error processing {file_path}: {str(e)}"
    finally:
        os.remove(file_path)  # 清理临时文件