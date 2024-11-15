import os
import re
from minio import Minio
from minio.error import S3Error

def filter_and_upload_to_minio(root_dirs):
    # MinIO客户端配置
    minio_client = Minio(
        endpoint="localhost:9000",
        access_key="minioadmin",
        secret_key="minioadmin",
        secure=False
    )

    bucket_name = "drawings"

    # 确保 bucket 存在
    if not minio_client.bucket_exists(bucket_name):
        minio_client.make_bucket(bucket_name)

    for root_dir in root_dirs:
        if not os.path.isdir(root_dir):
            print(f"根目录 {root_dir} 不存在。")
            continue

        # 获取地区代码（根目录名的第一个大写字母）
        region_code = os.path.basename(root_dir)[0].upper()
        print(f"\n处理根目录 '{root_dir}'，地区代码为 '{region_code}'：")

        for item in os.listdir(root_dir):
            item_path = os.path.join(root_dir, item)

            # 忽略根目录下的所有文件
            if os.path.isfile(item_path):
                print(f"  忽略根目录中的文件：{item}")
                continue

            # 处理符合条件的工厂目录
            if os.path.isdir(item_path):
                dir_name = os.path.basename(item_path)

                # 条件：目录名的第一个字符是否与地区代码匹配，并且格式符合“地区代码 + 5位数字”
                if dir_name[0].upper() != region_code or not re.match(rf"{region_code}\d{{5}}", dir_name[:6]):
                    print(f"  忽略目录：{dir_name}")
                    continue

                # 提取工厂号
                plant_number = dir_name[:6]
                print(f"  符合条件的工厂目录，工厂号为：{plant_number}")

                # 上传工厂目录下的直接文件，忽略所有二级目录
                for sub_item in os.listdir(item_path):
                    sub_item_path = os.path.join(item_path, sub_item)

                    # 仅上传直接文件
                    if os.path.isfile(sub_item_path):
                        # 目标路径为 `工厂号/文件名`
                        object_name = f"{plant_number}/{sub_item}"
                        
                        try:
                            # 上传文件到 MinIO
                            minio_client.fput_object(
                                bucket_name=bucket_name,
                                object_name=object_name,
                                file_path=sub_item_path
                            )
                            print(f"    已上传文件 {object_name} 到 bucket {bucket_name}。")
                        except S3Error as exc:
                            print(f"    文件上传失败：{exc}")

# 测试函数
def test_filter_and_upload():
    import tempfile
    import shutil

    # 创建临时目录结构用于测试
    temp_dir = tempfile.mkdtemp()
    print(f"创建的临时目录为 {temp_dir}")

    try:
        # 定义根目录，分别以 'Q'、'N' 和 'Z' 开头
        root_dirs = []
        for region_code in ['Q', 'N', 'Z']:
            root_dir = os.path.join(temp_dir, region_code)
            os.makedirs(root_dir, exist_ok=True)
            root_dirs.append(root_dir)

            # 创建应忽略的根目录文件
            with open(os.path.join(root_dir, "root_file.txt"), 'w') as f:
                f.write("这个文件应被忽略。")

            # 创建无效目录（不匹配地区代码）
            invalid_dir = os.path.join(root_dir, f"{chr(ord(region_code)+1)}ABCDE")
            os.makedirs(invalid_dir, exist_ok=True)

            # 创建无效目录（不匹配格式）
            invalid_dir2 = os.path.join(root_dir, f"{region_code}12AB3")
            os.makedirs(invalid_dir2, exist_ok=True)

            # 创建符合条件的工厂目录
            plant_dir_name = f"{region_code}12345_Plant"
            plant_dir_path = os.path.join(root_dir, plant_dir_name)
            os.makedirs(plant_dir_path, exist_ok=True)

            # 工厂目录下的直接文件
            with open(os.path.join(plant_dir_path, "plant_file.txt"), 'w') as f:
                f.write("这是工厂目录下的文件。")

            # 二级目录（应被忽略）
            second_level_dir = os.path.join(plant_dir_path, "Drawings")
            os.makedirs(second_level_dir, exist_ok=True)
            with open(os.path.join(second_level_dir, "drawing1.dwg"), 'w') as f:
                f.write("这是图纸1的内容。")

        # 调用函数进行筛选和上传
        filter_and_upload_to_minio(root_dirs)

    finally:
        # 测试完成后删除临时目录
        shutil.rmtree(temp_dir)
        print(f"\n已删除临时目录 {temp_dir}")

if __name__ == "__main__":
    test_filter_and_upload()
