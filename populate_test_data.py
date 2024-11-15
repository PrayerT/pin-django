# populate_test_data.py

import os
import django
import random
import string
from datetime import timedelta, datetime
from django.utils import timezone
from django.db.models import Sum

# 设置 Django 项目的环境变量
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pp.settings')  # 替换为你的项目名
django.setup()

from warehouse.models import Product, ShelfProduct, InventoryOperation, InventoryOperationDetail, Shelf, MoldSet

def generate_product_number():
    """生成格式为 Q****-***-* 的产品编号"""
    part1 = ''.join(random.choices(string.digits, k=4))
    part2 = ''.join(random.choices(string.digits, k=3))
    part3 = random.choice(string.digits)
    return f"Q{part1}-{part2}-{part3}"

def get_first_n_moldsets(n=20):
    """获取前 N 个 MoldSet，如果不足则创建"""
    existing_moldsets = list(MoldSet.objects.all()[:n])
    current_count = len(existing_moldsets)
    if current_count < n:
        for i in range(n - current_count):
            moldset = MoldSet.objects.create(name=f'MoldSet_{i+1}')
            existing_moldsets.append(moldset)
        print(f'Created {n - current_count} additional MoldSet instances.')
    return existing_moldsets

def get_existing_shelves():
    """获取已存在的货架，编号从 '111' 到 '938'"""
    shelves = Shelf.objects.filter(id__gte='111', id__lte='938')
    if not shelves.exists():
        print("没有找到编号从 '111' 到 '938' 的货架，请确保这些货架已创建。")
    else:
        print(f'Found {shelves.count()} existing shelves (编号从 "111" 到 "938").')
    return list(shelves)

def ensure_zero_shelf_exists():
    """确保 '000' 货架存在"""
    zero_shelf, created = Shelf.objects.get_or_create(
        id='000',
        defaults={'max_box_capacity': 100}  # 设置适当的最大箱数
    )
    if created:
        print("Created '000' temporary shelf.")
    else:
        print("'000' temporary shelf already exists.")
    return zero_shelf

def create_products(moldsets):
    """创建产品数据"""
    products = []
    product_numbers = set()

    for _ in range(50):  # 生成 50 个产品
        product_number = generate_product_number()
        while product_number in product_numbers:
            product_number = generate_product_number()
        product_numbers.add(product_number)

        product = Product(
            product_number=product_number,
            product_name=f"产品 {product_number}",
            mold_set=random.choice(moldsets),
            total_quantity=0,  # 初始库存为 0，稍后更新
            warning_value=random.randint(1000, 5000),  # 设置更合理的警戒值
            hardness_standard=round(random.uniform(10.0, 20.0), 2),
            tooth_resistance_standard=round(random.uniform(5.0, 15.0), 2),
            outer_diameter_standard=round(random.uniform(50.0, 100.0), 2),
            inner_diameter_standard=round(random.uniform(20.0, 40.0), 2),
            yield_rate=round(random.uniform(90.0, 100.0), 2),
        )
        products.append(product)

    Product.objects.bulk_create(products)
    print('Created 50 products.')

def create_inventory_operations(products, zero_shelf):
    """创建库存操作，确保出库数量不超过库存水平"""
    operations = []
    operation_details = []

    # 用于跟踪每个产品的库存物品数
    product_inventory = {product.id: 0 for product in products}

    # 创建入库操作，增加库存
    for _ in range(50):  # 创建 50 条入库操作
        operation_date_naive = datetime(2024, 9, 23) - timedelta(days=random.randint(0, 30))
        operation_date = timezone.make_aware(operation_date_naive)
        operation = InventoryOperation.objects.create(
            operation_type='inbound',
            details_json={},  # 可以根据需要填充具体详情
            created_at=operation_date,
        )
        operations.append(operation)

        num_details = random.randint(1, 5)
        selected_products = random.sample(products, num_details)

        for product in selected_products:
            shelves = [shelf for shelf in get_existing_shelves() if shelf.id != '000']
            if not shelves:
                print("没有可用的货架进行入库操作。")
                continue
            shelf = random.choice(shelves)

            box_count = random.randint(1, 20)  # 每货架的箱数为 1 到 20
            # 确保 items_per_box 不超过 quantity
            quantity = random.randint(10, 300)
            items_per_box = random.randint(1, min(300, quantity))
            total_quantity = box_count * items_per_box

            detail = InventoryOperationDetail(
                operation=operation,
                product=product,
                shelf=shelf,
                box_count=box_count,
                items_per_box=items_per_box,
                total_quantity=total_quantity,
            )
            operation_details.append(detail)

            # 更新库存物品数
            product_inventory[product.id] += total_quantity

    # 批量创建入库操作明细
    InventoryOperationDetail.objects.bulk_create(operation_details)
    print('Created 50 inbound inventory operations.')

    # 创建出库操作，确保出库数量不超过库存物品数
    operation_details = []
    for _ in range(50):  # 创建 50 条出库操作
        operation_date_naive = datetime(2024, 9, 23) - timedelta(days=random.randint(0, 30))
        operation_date = timezone.make_aware(operation_date_naive)
        operation = InventoryOperation.objects.create(
            operation_type='outbound',
            details_json={},  # 可以根据需要填充具体详情
            created_at=operation_date,
        )
        operations.append(operation)

        # 仅选择有库存的产品
        available_products = [product for product in products if product_inventory[product.id] > 0]
        if not available_products:
            print('No available products with stock for outbound operations.')
            break  # 无可用库存，停止生成出库操作
        num_details = random.randint(1, min(5, len(available_products)))
        selected_products = random.sample(available_products, num_details)

        for product in selected_products:
            max_quantity = product_inventory[product.id]
            quantity = random.randint(1, max_quantity)  # 出库数量不超过库存物品数

            # 确保 items_per_box 不超过 quantity
            items_per_box = random.randint(1, min(300, quantity))
            box_count = (quantity + items_per_box - 1) // items_per_box  # 计算需要的箱数，向上取整

            detail = InventoryOperationDetail(
                operation=operation,
                product=product,
                shelf=zero_shelf,  # 使用 '000' 货架进行出库
                box_count=box_count,
                items_per_box=items_per_box,
                total_quantity=quantity,
            )
            operation_details.append(detail)

            # 更新库存物品数
            product_inventory[product.id] -= quantity

    # 批量创建出库操作明细
    if operation_details:
        InventoryOperationDetail.objects.bulk_create(operation_details)
        print('Created outbound inventory operations.')

    # 更新产品的 total_quantity
    for product in products:
        inbound_total = InventoryOperationDetail.objects.filter(
            product=product,
            operation__operation_type='inbound'
        ).aggregate(total_inbound=Sum('total_quantity'))['total_inbound'] or 0
        outbound_total = InventoryOperationDetail.objects.filter(
            product=product,
            operation__operation_type='outbound'
        ).aggregate(total_outbound=Sum('total_quantity'))['total_outbound'] or 0
        product.total_quantity = inbound_total - outbound_total
        if product.total_quantity < 0:
            product.total_quantity = 0  # 防止负数
        product.save()

    print('Updated products total_quantity based on inventory operations.')

def create_shelf_products(products):
    """根据入库操作分配产品到货架，确保每个货架的产品种数为 0~2，箱数为 0~20，并保留部分货架为空"""
    operations = InventoryOperation.objects.filter(operation_type='inbound').order_by('created_at')
    shelf_products = []

    # 获取所有货架，排除 '000'
    all_shelves = [shelf for shelf in get_existing_shelves() if shelf.id != '000']
    # 随机选择一部分货架用于存放产品，剩余货架保持为空
    num_shelves_to_use = int(len(all_shelves) * 0.7)  # 使用 70% 的货架
    used_shelves = random.sample(all_shelves, num_shelves_to_use)
    used_shelves_set = set(used_shelves)

    # 初始化每个货架的产品种数和箱数
    shelf_product_count = {shelf.id: 0 for shelf in used_shelves}
    shelf_box_count = {shelf.id: 0 for shelf in used_shelves}

    # 跟踪每个货架和产品的组合
    shelf_inventory = {}

    for operation in operations:
        operation_details = InventoryOperationDetail.objects.filter(operation=operation)
        for detail in operation_details:
            product = detail.product
            shelf = detail.shelf if detail.shelf in used_shelves_set else random.choice(used_shelves)

            # 检查货架的产品种数限制
            if shelf_product_count[shelf.id] >= 2:
                continue  # 该货架的产品种数已达上限，选择下一个货架

            # 检查货架的箱数限制
            if shelf_box_count[shelf.id] >= 20:
                continue  # 该货架的箱数已达上限，选择下一个货架

            box_count = min(detail.box_count, 20 - shelf_box_count[shelf.id])  # 确保箱数不超过 20
            if box_count <= 0:
                continue  # 无可用箱数，跳过

            items_per_box = detail.items_per_box
            inbound_time = operation.created_at

            key = (shelf.id, product.id)
            if key in shelf_inventory:
                shelf_product = shelf_inventory[key]
                shelf_product.box_count += box_count
                shelf_product.items_per_box = items_per_box  # 保留最新的每箱物品数量
                shelf_product.inbound_time = inbound_time  # 更新入库时间
            else:
                shelf_product = ShelfProduct(
                    shelf=shelf,
                    product=product,
                    box_count=box_count,
                    items_per_box=items_per_box,
                    inbound_time=inbound_time
                )
                shelf_products.append(shelf_product)
                shelf_inventory[key] = shelf_product
                shelf_product_count[shelf.id] += 1  # 增加货架的产品种数

            shelf_box_count[shelf.id] += box_count  # 更新货架的箱数

    ShelfProduct.objects.bulk_create(shelf_products)
    print('Created shelf products with constraints.')

def update_shelf_products_after_outbound():
    """根据出库操作更新货架产品的箱数"""
    outbound_operations = InventoryOperation.objects.filter(operation_type='outbound').order_by('created_at')
    for operation in outbound_operations:
        operation_details = InventoryOperationDetail.objects.filter(operation=operation)
        for detail in operation_details:
            product = detail.product
            quantity = detail.total_quantity

            # 获取该产品的货架产品记录，按箱数排序
            shelf_products = ShelfProduct.objects.filter(product=product, box_count__gt=0).order_by('-box_count')
            remaining_quantity_to_remove = quantity

            for shelf_product in shelf_products:
                if remaining_quantity_to_remove <= 0:
                    break
                if shelf_product.box_count * shelf_product.items_per_box <= remaining_quantity_to_remove:
                    # 移除整个货架产品的数量
                    remaining_quantity_to_remove -= shelf_product.box_count * shelf_product.items_per_box
                    shelf_product.box_count = 0
                    shelf_product.save()
                else:
                    # 部分移除
                    boxes_to_remove = remaining_quantity_to_remove // shelf_product.items_per_box
                    if boxes_to_remove == 0:
                        boxes_to_remove = 1  # 至少移除一箱
                    shelf_product.box_count -= boxes_to_remove
                    remaining_quantity_to_remove -= boxes_to_remove * shelf_product.items_per_box
                    shelf_product.save()

            # 删除箱数为 0 的记录
            ShelfProduct.objects.filter(product=product, box_count=0).delete()

    print('Updated shelf products after outbound operations.')

if __name__ == '__main__':
    print('Starting test data population...')
    zero_shelf = ensure_zero_shelf_exists()
    existing_shelves = get_existing_shelves()
    moldsets = get_first_n_moldsets(20)
    create_products(moldsets)
    products = list(Product.objects.all())
    create_inventory_operations(products, zero_shelf)
    create_shelf_products(products)
    update_shelf_products_after_outbound()
    print('Test data population completed.') 
