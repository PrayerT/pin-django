import io
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from minio import Minio
from zipfile import ZipFile, BadZipFile
import logging
import os
from django.conf import settings
import re
from django.utils.encoding import escape_uri_path
from drawings.models import MinioFileIndex
from django.utils import timezone

logger = logging.getLogger(__name__)

# 初始化 MinIO 客户端
minio_client = Minio(
    settings.MINIO_ENDPOINT,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=settings.MINIO_USE_SSL
)

# 用于存储总体进度的变量
overall_progress = 0

# 上传页面视图
def drawing_upload_view(request):
    return render(request, 'drawings_upload.html')

# 处理文件上传和解析
@csrf_exempt
@require_POST
def file_upload(request):
    global overall_progress
    files = request.FILES.getlist('files')
    response_data = {}
    errors = []
    total_files = len(files)
    processed_files = 0

    overall_progress = 0  # 重置总体进度

    for file in files:
        try:
            file_name = file.name
            name_without_ext = os.path.splitext(file_name)[0]

            # 处理 ZIP 文件
            if file_name.lower().endswith('.zip'):
                # 文件名格式验证
                if not re.match(r'^[A-Z]\d{5}\.zip$', file_name, re.IGNORECASE):
                    errors.append(f'ZIP文件名不符合规则: {file_name}')
                    continue

                zip_file = ZipFile(file)
                zip_contents = zip_file.namelist()
                response_data[file_name] = []

                for item in zip_contents:
                    response_data[file_name].append(item)

                    # 从 ZIP 中逐个提取文件并上传到 MinIO
                    with zip_file.open(item) as extracted_file:
                        file_data = extracted_file.read()
                        file_size = len(file_data)
                        minio_path = os.path.join(name_without_ext, item)

                        # 存储文件到 MinIO
                        minio_client.put_object(
                            "drawings",
                            minio_path,
                            io.BytesIO(file_data),
                            length=file_size,
                            part_size=10 * 1024 * 1024  # 10 MB part size
                        )

                        # 保存文件信息到数据库索引，使用当前时间
                        MinioFileIndex.objects.update_or_create(
                            file_name=minio_path,
                            defaults={
                                'file_size': file_size,
                                'last_modified': timezone.now()
                            }
                        )

                processed_files += 1
                overall_progress = int((processed_files / total_files) * 100)

            # 处理非 ZIP 文件
            else:
                # 提取前6位字符进行格式验证
                prefix_match = re.match(r'^([A-Z]\d{5})[\s\-_]?.*', file_name, re.IGNORECASE)
                if prefix_match:
                    prefix = prefix_match.group(1)
                    if not re.match(r'^[A-Z]\d{5}$', prefix, re.IGNORECASE):
                        errors.append(f'文件名不符合规则: {file_name}')
                        continue

                    file_data = file.read()
                    file_size = len(file_data)
                    minio_path = os.path.join(prefix, file_name)

                    # 存储文件到 MinIO
                    minio_client.put_object(
                        "drawings",
                        minio_path,
                        io.BytesIO(file_data),
                        length=file_size,
                        part_size=10 * 1024 * 1024  # 10 MB part size
                    )

                    # 保存文件信息到数据库索引，使用当前时间
                    MinioFileIndex.objects.update_or_create(
                        file_name=minio_path,
                        defaults={
                            'file_size': file_size,
                            'last_modified': timezone.now()
                        }
                    )

                    response_data[file_name] = [file_name]
                    processed_files += 1
                    overall_progress = int((processed_files / total_files) * 100)
                else:
                    errors.append(f'文件名不符合规则: {file_name}')
                    continue

        except BadZipFile:
            errors.append(f'文件 {file_name} 不是有效的 ZIP 文件')
            logger.error(f'Bad ZIP file: {file_name}')
        except Exception as e:
            errors.append(f'处理文件 {file_name} 时出错: {str(e)}')
            logger.error(f"Error processing file {file_name}: {str(e)}")

    overall_progress = 100  # 解析完成

    if errors:
        return JsonResponse({'errors': errors}, status=400)

    return JsonResponse(response_data, status=200)

# 获取总体上传进度的视图
def get_progress(request):
    return JsonResponse({'progress': overall_progress}, status=200)

# 处理文件存储到 MinIO
@csrf_exempt
@require_POST
def store_files(request):
    global overall_progress
    files = request.FILES.getlist('files')
    response_data = {}
    errors = []
    total_files = len(files)
    processed_files = 0

    overall_progress = 0  # 重置总体进度

    for file in files:
        try:
            file_name = file.name
            name_without_ext = os.path.splitext(file_name)[0]

            if file_name.lower().endswith('.zip'):
                # 处理 ZIP 文件
                if not re.match(r'^[A-Z]\d{5}\.zip$', file_name, re.IGNORECASE):
                    errors.append(f'ZIP文件名不符合规则: {file_name}')
                    continue

                prefix = name_without_ext
                zip_file = ZipFile(file)
                zip_contents = zip_file.namelist()
                for item in zip_contents:
                    with zip_file.open(item) as extracted_file:
                        file_data = extracted_file.read()
                        file_size = len(file_data)
                        minio_path = os.path.join(prefix, item)

                        # 存储文件到 MinIO
                        minio_client.put_object(
                            "drawings",
                            minio_path,
                            io.BytesIO(file_data),
                            length=file_size,
                            part_size=10 * 1024 * 1024  # 10 MB part size
                        )

                        # 保存文件信息到数据库索引，使用当前时间
                        MinioFileIndex.objects.update_or_create(
                            file_name=minio_path,
                            defaults={
                                'file_size': file_size,
                                'last_modified': timezone.now()
                            }
                        )

                processed_files += 1
                overall_progress = int((processed_files / total_files) * 100)
                response_data[file_name] = f"已存储文件：{file_name}"

            else:
                # 非 ZIP 文件，提取前6位字符
                prefix_match = re.match(r'^([A-Z]\d{5})[\s\-_]?.*', file_name, re.IGNORECASE)
                if prefix_match:
                    prefix = prefix_match.group(1)
                    if not re.match(r'^[A-Z]\d{5}$', prefix, re.IGNORECASE):
                        errors.append(f'文件名不符合规则: {file_name}')
                        continue

                    file_data = file.read()
                    file_size = len(file_data)
                    minio_path = os.path.join(prefix, file_name)

                    # 存储文件到 MinIO
                    minio_client.put_object(
                        "drawings",
                        minio_path,
                        io.BytesIO(file_data),
                        length=file_size,
                        part_size=10 * 1024 * 1024  # 10 MB part size
                    )

                    # 保存文件信息到数据库索引，使用当前时间
                    MinioFileIndex.objects.update_or_create(
                        file_name=minio_path,
                        defaults={
                            'file_size': file_size,
                            'last_modified': timezone.now()
                        }
                    )

                    processed_files += 1
                    overall_progress = int((processed_files / total_files) * 100)
                    response_data[file_name] = f"已存储文件：{file_name}"
                else:
                    errors.append(f'文件名不符合规则: {file_name}')
                    continue

        except Exception as e:
            errors.append(f'存储文件 {file_name} 时出错: {str(e)}')
            logger.error(f"Error storing file {file_name}: {str(e)}")

    overall_progress = 100  # 存储完成

    if errors:
        return JsonResponse({'errors': errors}, status=500)

    return JsonResponse(response_data, status=200)

def drawings_download_view(request):
    return render(request, 'drawings_download.html')

def search_files(request):
    query = request.GET.get('query', '').lower()
    result = []

    # 使用 Django ORM 查询包含关键字的文件名
    files = MinioFileIndex.objects.filter(file_name__icontains=query)[:100]  # 设置查询限制，避免返回过多数据

    for file in files:
        result.append({
            'name': file.file_name,  # 文件完整路径
            'size': file.file_size,
            'last_modified': file.last_modified.isoformat(),
        })

    return JsonResponse(result, safe=False)

def download_file(request):
    filename = request.GET.get('filename')
    bucket_name = 'drawings'

    try:
        # 从数据库中查找文件记录
        file_record = MinioFileIndex.objects.get(file_name=filename)

        # 从 MinIO 获取文件流
        response = minio_client.get_object(bucket_name, file_record.file_name)
        response_data = response.read()
        response.close()
        response.release_conn()

        # 提取文件路径的最后一级作为下载文件名
        download_name = os.path.basename(file_record.file_name)
        download_name_encoded = escape_uri_path(download_name)

        # 设置响应头，下载时文件名为最后一级的文件名
        response = HttpResponse(response_data, content_type='application/octet-stream')
        response['Content-Disposition'] = f'attachment; filename="{download_name_encoded}"'
        return response
    except MinioFileIndex.DoesNotExist:
        return HttpResponse('File not found', status=404)
    except Exception as e:
        return HttpResponse(f'Error downloading file: {e}', status=500)
