from django.shortcuts import get_object_or_404, render, redirect
from .models import *
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
from django.db.models import Count
from datetime import timedelta

# -----------------------------------------------------------------------入库处理逻辑
def inbound_single_product(product, quantity, merge_flag=False):
    """单一产品的入库逻辑，优先填满已有该产品的未满货架格"""
    remaining_quantity = quantity
    arrangement = []

    # Step 1: 计算能整除的部分
    full_boxes = remaining_quantity // product.items_per_box
    remaining_boxes = remaining_quantity % product.items_per_box  # 剩余的箱数

    # Step 2: 优先选择只存放该产品且未满的货架格
    single_product_unfilled_shelves = ShelfProduct.objects.filter(
        product=product,
        shelf__max_box_capacity__gt=models.F('box_count')
    ).annotate(
        product_count=models.Count('shelf__shelfproduct')
    ).filter(product_count=1).order_by('shelf__code[2]', 'shelf__code[0]', 'shelf__code[1]')
    
    for shelf_product in single_product_unfilled_shelves:
        available_space = shelf_product.shelf.max_box_capacity - shelf_product.box_count
        if full_boxes > 0:
            allocate_quantity = min(available_space, full_boxes * product.items_per_box)
            shelf_product.box_count += allocate_quantity
            shelf_product.save()
            full_boxes -= allocate_quantity // product.items_per_box
            arrangement.append({"shelf": shelf_product.shelf.code, "allocated_boxes": allocate_quantity})
            if full_boxes <= 0:
                break

    # Step 3: 处理余数部分
    if remaining_boxes > 0:
        if merge_flag:
            # 查找拼格条件下是否有其他未满的货架
            partially_filled_shelves = ShelfProduct.objects.filter(
                product=product,
                shelf__max_box_capacity__gt=models.F('box_count')
            ).order_by('shelf__code[2]', 'shelf__code[0]', 'shelf__code[1]')
            
            for shelf_product in partially_filled_shelves:
                available_space = shelf_product.shelf.max_box_capacity - shelf_product.box_count
                allocate_quantity = min(available_space, remaining_boxes)
                shelf_product.box_count += allocate_quantity
                shelf_product.save()
                remaining_boxes -= allocate_quantity
                arrangement.append({"shelf": shelf_product.shelf.code, "allocated_boxes": allocate_quantity})
                if remaining_boxes <= 0:
                    break

        # 若仍有剩余，或未启用拼格，则单独使用新货架
        if remaining_boxes > 0:
            empty_shelf = Shelf.objects.filter(shelfproduct__isnull=True).order_by('code[2]', 'code[0]', 'code[1]').first()
            if empty_shelf:
                create_shelf_product(empty_shelf, product, remaining_boxes)
                arrangement.append({"shelf": empty_shelf.code, "allocated_boxes": remaining_boxes})

    return arrangement

# 创建货架产品记录
def create_shelf_product(shelf, product, quantity):
    """创建货架产品记录"""
    shelf_product, created = ShelfProduct.objects.get_or_create(
        shelf=shelf,
        product=product,
        defaults={'box_count': quantity, 'inbound_time': timezone.now()}
    )
    if not created:
        shelf_product.box_count += quantity
        shelf_product.save()

    # 记录操作到 InventoryOperation 表中
    InventoryOperation.objects.create(
        operation_type='inbound',
        product=product,
        shelf=shelf,
        quantity=quantity,
        details_json={'description': 'Inbound operation with merge flag'}
    )

# 处理入库请求
@csrf_exempt
def inbound_view(request):
    if request.method == 'POST':
        try:
            # 解析上传的 JSON 数据
            data = json.loads(request.body)
            product_arrangements = []  # 存储每个产品的入库安排

            for product_data in data['products']:
                product_number = product_data['product_number']
                quantity = product_data['box_count']

                # 获取产品对象
                product = Product.objects.get(product_number=product_number)
                
                # 调用入库逻辑并获取存放位置
                storage_arrangement = inbound_single_product(product, quantity, merge_flag=True)

                # 构建返回的货架安排
                product_arrangements.append({
                    'product_number': product_number,
                    'storage_arrangement': storage_arrangement
                })

            return JsonResponse({'status': 'success', 'arrangements': product_arrangements})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)

# -----------------------------------------------------------------------处理出库的逻辑
def outbound_single_product(product, quantity):
    """单一产品的出库逻辑，优先腾空货架"""
    remaining_quantity = quantity
    arrangement = []

    # 按照优先顺序（货架中的箱数由小到大排序，尽量减少货架复杂度）
    shelves_with_product = ShelfProduct.objects.filter(product=product).order_by('box_count')

    for shelf_product in shelves_with_product:
        if shelf_product.box_count >= remaining_quantity:
            shelf_product.box_count -= remaining_quantity
            if shelf_product.box_count == 0:
                shelf_product.delete()  # 如果箱数为0，删除记录
            else:
                shelf_product.save()

            arrangement.append({"shelf": shelf_product.shelf.code, "removed_boxes": remaining_quantity})
            
            # 记录出库操作
            InventoryOperation.objects.create(
                operation_type='outbound',
                product=product,
                shelf=shelf_product.shelf,
                quantity=remaining_quantity,
                details_json={'description': 'Outbound operation'}
            )
            
            return arrangement, 0  # 完成出库

        else:
            # 当前货架的箱数不足，先取出该货架的所有箱子
            arrangement.append({"shelf": shelf_product.shelf.code, "removed_boxes": shelf_product.box_count})
            remaining_quantity -= shelf_product.box_count
            shelf_product.delete()  # 移除货架上的产品记录

            # 记录操作
            InventoryOperation.objects.create(
                operation_type='outbound',
                product=product,
                shelf=shelf_product.shelf,
                quantity=shelf_product.box_count,
                details_json={'description': 'Partial outbound operation'}
            )

    return arrangement, remaining_quantity  # 返回未完成的部分

# 处理出库请求
@csrf_exempt
def outbound_view(request):
    if request.method == 'POST':
        try:
            # 解析上传的 JSON 数据
            data = json.loads(request.body)
            product_arrangements = []  # 存储每个产品的出库安排

            for product_data in data['products']:
                product_number = product_data['product_number']
                quantity = product_data['box_count']

                # 获取产品对象
                product = Product.objects.get(product_number=product_number)
                
                # 调用出库逻辑并获取出库位置
                storage_arrangement, remaining_quantity = outbound_single_product(product, quantity)

                if remaining_quantity > 0:
                    return JsonResponse({
                        'status': 'error', 
                        'message': f'Not enough stock for product {product_number}.'
                    }, status=400)

                # 构建返回的货架安排
                product_arrangements.append({
                    'product_number': product_number,
                    'outbound_arrangement': storage_arrangement
                })

            return JsonResponse({'status': 'success', 'arrangements': product_arrangements})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)

# 筛选出可并库的货架格组合
def find_mergeable_shelves():
    """返回可并库的货架格组合"""
    merge_combinations = []

    # 获取只包含一种产品且未满的货架格
    single_product_shelves = ShelfProduct.objects.annotate(
        product_count=Count('shelf__shelfproduct')
    ).filter(product_count=1)

    # 组合可能并库的货架格
    for i, shelf1 in enumerate(single_product_shelves):
        for j, shelf2 in enumerate(single_product_shelves):
            if i != j and shelf1.product == shelf2.product:
                combined_box_count = shelf1.box_count + shelf2.box_count
                if combined_box_count <= shelf1.shelf.max_box_capacity:
                    merge_combinations.append({
                        'shelf1': {
                            'code': shelf1.shelf.code,
                            'product_number': shelf1.product.product_number,
                            'box_count': shelf1.box_count
                        },
                        'shelf2': {
                            'code': shelf2.shelf.code,
                            'product_number': shelf2.product.product_number,
                            'box_count': shelf2.box_count
                        },
                        'combined_box_count': combined_box_count
                    })
    return merge_combinations

# 显示可并库的组合
@csrf_exempt
def show_merge_combinations(request):
    if request.method == 'GET':
        try:
            merge_combinations = find_mergeable_shelves()
            return JsonResponse({'status': 'success', 'merge_combinations': merge_combinations})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)

# 执行并库操作
def perform_merge(shelf1, shelf2):
    """执行并库操作，将 shelf2 的箱数合并到 shelf1 中"""
    shelf1.box_count += shelf2.box_count
    shelf1.save()
    shelf2.delete()  # 删除 shelf2 的记录

    # 记录操作
    InventoryOperation.objects.create(
        operation_type='merge',
        product=shelf1.product,
        shelf=shelf1.shelf,
        quantity=shelf1.box_count,
        details_json={'description': f'Merged from {shelf2.shelf.code} to {shelf1.shelf.code}'}
    )

# 确认并库操作
@csrf_exempt
def confirm_merge(request):
    if request.method == 'POST':
        try:
            # 解析客户端发送的并库组合序号
            data = json.loads(request.body)
            selected_combination_index = data.get('combination_index')

            # 获取并库组合
            merge_combinations = find_mergeable_shelves()
            selected_combination = merge_combinations[selected_combination_index]

            # 获取货架对象
            shelf1_code = selected_combination['shelf1']['code']
            shelf2_code = selected_combination['shelf2']['code']
            shelf1 = ShelfProduct.objects.get(shelf__code=shelf1_code)
            shelf2 = ShelfProduct.objects.get(shelf__code=shelf2_code)

            # 执行并库
            perform_merge(shelf1, shelf2)

            return JsonResponse({'status': 'success', 'message': 'Merge operation successful'})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)

def find_shelf_for_inbound(product, quantity):
    # 获取所有空的货架格，按优先级进行排序（列数 -> 货架号 -> 行数）
    empty_shelves = Shelf.objects.filter(shelfproduct__isnull=True).order_by('code[2]', 'code[0]', 'code[1]')

    if empty_shelves.exists():
        for shelf in empty_shelves:
            if shelf.max_box_capacity >= quantity:
                return shelf, quantity  # 完全存放到一个空货架格

    # 没有空货架格时，检查已有该产品的货架格
    shelves_with_product = ShelfProduct.objects.filter(product=product).order_by('shelf__code[2]', 'shelf__code[0]', 'shelf__code[1]')
    
    for shelf_product in shelves_with_product:
        available_space = shelf_product.shelf.max_box_capacity - shelf_product.box_count
        if available_space >= quantity:
            return shelf_product.shelf, quantity  # 全部安排在该货架格中

    # 如果所有货架格都无法一次性容纳全部箱数，则分散安排
    allocation = []
    remaining_quantity = quantity
    for shelf_product in shelves_with_product:
        available_space = shelf_product.shelf.max_box_capacity - shelf_product.box_count
        if available_space > 0:
            allocated = min(available_space, remaining_quantity)
            allocation.append((shelf_product.shelf, allocated))
            remaining_quantity -= allocated
            if remaining_quantity <= 0:
                break

    if remaining_quantity > 0:
        return allocation, remaining_quantity  # 返回部分分配成功的货架信息
    return allocation, 0

def find_shelf_for_prioritized_outbound(product, quantity):
    # 获取只存储一种产品的货架格，按优先级（货架中的箱数由小到大排序，便于清空）
    single_product_shelves = ShelfProduct.objects.filter(product=product).annotate(
        product_count=models.Count('shelf__shelfproduct')
    ).filter(product_count=1).order_by('box_count')

    allocation = []
    remaining_quantity = quantity

    # 优先从只存储一种产品的货架中出库
    for shelf_product in single_product_shelves:
        if shelf_product.box_count >= remaining_quantity:
            allocation.append((shelf_product.shelf, remaining_quantity))
            return allocation, 0  # 一次性出库完成并清空货架
        else:
            allocation.append((shelf_product.shelf, shelf_product.box_count))
            remaining_quantity -= shelf_product.box_count

    # 如果只存储一种产品的货架不够，处理包含多种产品的货架
    if remaining_quantity > 0:
        multi_product_shelves = ShelfProduct.objects.filter(product=product).annotate(
            product_count=models.Count('shelf__shelfproduct')
        ).filter(product_count__gt=1).order_by('box_count')

        for shelf_product in multi_product_shelves:
            if shelf_product.box_count >= remaining_quantity:
                allocation.append((shelf_product.shelf, remaining_quantity))
                return allocation, 0  # 出库完成
            else:
                allocation.append((shelf_product.shelf, shelf_product.box_count))
                remaining_quantity -= shelf_product.box_count

    return allocation, remaining_quantity  # 返回未完成的部分

@csrf_exempt
def organize_shelves(request):
    if request.method == 'POST':
        try:
            # 解析客户端发送的 JSON 数据
            data = json.loads(request.body)
            arrangements = []  # 存储每个货架格的整理结果

            for shelf_data in data['shelves']:
                shelf_code = shelf_data['shelf_code']
                shelf = Shelf.objects.get(code=shelf_code)

                # 删除该货架格上已有的产品
                ShelfProduct.objects.filter(shelf=shelf).delete()

                # 遍历该货架格中的产品并重新设置
                for product_data in shelf_data['products']:
                    product_number = product_data['product_number']
                    box_count = product_data['box_count']
                    inbound_time_str = product_data.get('inbound_time', '')

                    # 如果没有提供入库时间，默认设置为三年前
                    if inbound_time_str:
                        inbound_time = timezone.datetime.strptime(inbound_time_str, '%Y-%m-%d %H:%M:%S')
                    else:
                        inbound_time = timezone.now() - timedelta(days=3*365)  # 三年前

                    # 获取产品对象
                    product = Product.objects.get(product_number=product_number)

                    # 创建新的记录，覆盖旧的
                    ShelfProduct.objects.create(
                        shelf=shelf,
                        product=product,
                        box_count=box_count,
                        inbound_time=inbound_time  # 使用客户端提供的或默认的入库时间
                    )

                    arrangements.append({
                        'shelf_code': shelf_code,
                        'product_number': product_number,
                        'box_count': box_count,
                        'inbound_time': inbound_time.strftime('%Y-%m-%d %H:%M:%S')
                    })

            return JsonResponse({'status': 'success', 'arrangements': arrangements})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)
