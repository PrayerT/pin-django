# rollback_test_data.py

import os
import django
from django.utils import timezone
from datetime import datetime, timedelta

# 设置 Django 项目的环境变量
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pp.settings')  # 替换为你的项目名
django.setup()

from warehouse.models import Product, ShelfProduct, InventoryOperation, InventoryOperationDetail, Shelf, MoldSet

def rollback_test_data():
    """回滚测试数据，删除本次插入的所有记录"""

    # 定义测试数据的日期范围
    test_date = datetime(2024, 9, 23)
    start_date = test_date - timedelta(days=30)
    end_date = test_date + timedelta(days=1)

    # 删除库存操作明细
    details_deleted, _ = InventoryOperationDetail.objects.filter(
        operation__created_at__range=(start_date, end_date)
    ).delete()
    print(f'Deleted {details_deleted} inventory operation details.')

    # 删除库存操作
    operations_deleted, _ = InventoryOperation.objects.filter(
        created_at__range=(start_date, end_date)
    ).delete()
    print(f'Deleted {operations_deleted} inventory operations.')

    # 删除货架产品
    shelf_products_deleted, _ = ShelfProduct.objects.filter(
        inbound_time__range=(start_date, end_date)
    ).delete()
    print(f'Deleted {shelf_products_deleted} shelf products.')

    # 删除产品
    products_deleted, _ = Product.objects.filter(
        product_number__startswith='Q'
    ).delete()
    print(f'Deleted {products_deleted} products.')

    # 不删除货架和 MoldSet
    print('Skipped deleting shelves and MoldSet instances.')

    print('Test data rollback completed.')

if __name__ == '__main__':
    print('Starting test data rollback...')
    rollback_test_data()
