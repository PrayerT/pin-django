from django.shortcuts import get_object_or_404, render, redirect
from .models import MoldModule, MoldSet
from .table_models import HideShowFilter, ModelFilter, PageItems, ModelChoices
from .table_forms import MoldSetForm
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.http import JsonResponse, HttpResponse
from django.views import View
import csv
import json
from django.db.models import Q
from django.utils import timezone
import pytz

# 创建或更新过滤条件
def create_filter(request):
    if request.method == "POST":
        # 先删除所有现有的筛选条件
        ModelFilter.objects.filter(parent=ModelChoices.MOLDSET).delete()

        # 然后添加新的筛选条件
        keys = request.POST.getlist('key')
        values = request.POST.getlist('value')
        for i in range(len(keys)):
            key = keys[i]
            value = values[i]
            ModelFilter.objects.create(
                parent=ModelChoices.MOLDSET,
                key=key,
                value=value
            )
        return redirect(reverse('mold_management'))

@login_required
def search_moldsets(request):
    query = request.GET.get('q', '').strip()
    page_number = request.GET.get('page', 1)
    items_per_page = request.GET.get('items', 10)  # 从前端传递的每页显示条数

    if query:
        mold_sets = MoldSet.objects.filter(
            Q(code__icontains=query) | Q(name__icontains=query)
        )
    else:
        mold_sets = MoldSet.objects.all()
    
    paginator = Paginator(mold_sets, items_per_page)  # 分页
    try:
        page_obj = paginator.page(page_number)
    except:
        page_obj = paginator.page(1)
    
    # 构建返回的 JSON 数据
    mold_sets_data = []
    for mold_set in page_obj.object_list:
        mold_sets_data.append({
            'id': mold_set.id,
            'code': mold_set.code,
            'name': mold_set.name,
            'location': mold_set.location,
            'partitions': mold_set.partitions,  # 直接传递原始分区字母
            'available_sets': mold_set.available_sets,
            'warning_threshold': mold_set.warning_threshold,
            'status': mold_set.status,
            'person_in_charge': mold_set.person_in_charge,
        })
    
    # 构建分页信息
    pagination_data = {
        'has_previous': page_obj.has_previous(),
        'has_next': page_obj.has_next(),
        'num_pages': paginator.num_pages,
        'current_page': page_obj.number,
        'page_range': list(paginator.page_range),
    }
    
    return JsonResponse({'mold_sets': mold_sets_data, 'pagination': pagination_data})

# 处理分页项数的函数
def create_page_items(request):
    if request.method == 'POST':
        items = request.POST.get('items')
        PageItems.objects.update_or_create(
            parent=ModelChoices.MOLDSET,
            defaults={'items_per_page': items}
        )
        return redirect(reverse('mold_management'))

# 处理列显示/隐藏的函数
def create_hide_show_filter(request):
    if request.method == "POST":
        data_str = list(request.POST.keys())[0]
        data = json.loads(data_str)
        HideShowFilter.objects.update_or_create(
            parent=ModelChoices.MOLDSET,
            key=data.get('key'),
            defaults={'value': data.get('value')}
        )
        return JsonResponse({'message': 'Model updated successfully'})
    return JsonResponse({'error': 'Invalid request'}, status=400)

# 删除过滤条件
def delete_filter(request, id):
    ModelFilter.objects.get(id=id, parent=ModelChoices.MOLDSET).delete()
    return redirect(reverse('mold_management'))

# 核心视图函数
def table_datatables(request):
    db_field_names = [field.name for field in MoldSet._meta.get_fields() if field.name not in ['modules', 'operationrecord']]

    # hide show column
    field_names = []
    for field_name in db_field_names:
        fields, _ = HideShowFilter.objects.get_or_create(key=field_name, parent=ModelChoices.MOLDSET)
        field_names.append(fields)

    # 获取所有反向关系字段名称
    reverse_fields = [field.name for field in MoldSet._meta.get_fields() if (field.one_to_many or field.one_to_one or field.many_to_many) and field.auto_created]

    filter_string = {}
    filter_instance = ModelFilter.objects.filter(parent=ModelChoices.MOLDSET)
    for filter_data in filter_instance:
        if filter_data.key not in reverse_fields:
            filter_string[f'{filter_data.key}__icontains'] = filter_data.value


    order_by = request.GET.get('order_by', '-id')
    queryset = MoldSet.objects.filter(**filter_string).order_by(order_by)
    form = MoldSetForm()

    # pagination
    page_items = PageItems.objects.filter(parent=ModelChoices.MOLDSET).last()
    items = 25
    if page_items:
        items = page_items.items_per_page

    page = request.GET.get('page', 1)
    paginator = Paginator(queryset, items)
    try:
        mold_sets = paginator.page(page)
    except PageNotAnInteger:
        return redirect(reverse('mold_management'))
    except EmptyPage:
        return redirect(reverse('mold_management'))

    if request.method == 'POST':
        form = MoldSetForm(request.POST)
        if form.is_valid():
            return post_request_handling(request, form)
    
    # 获取报损记录的页码
    damage_page = request.GET.get('page_damage', 1)
    
    # 对报损记录进行分页处理
    damage_paginator = Paginator(damage_operation_data, items)  # 使用与其他表格相同的每页条数
    try:
        damage_operations_page = damage_paginator.page(damage_page)
    except PageNotAnInteger:
        damage_operations_page = damage_paginator.page(1)
    except EmptyPage:
        damage_operations_page = damage_paginator.page(damage_paginator.num_pages)

    context = {
        'segment': 'tables',
        'parent': 'apps',
        'form': form,
        'mold_sets': mold_sets,
        'total_items': MoldSet.objects.count(),
        'db_field_names': db_field_names,
        'field_names': field_names,
        'filter_instance': filter_instance,
        'items': items,
        'damage_operations_page': damage_operations_page,  # 添加分页后的报损记录到上下文
    }
    
    # 添加分区映射
    PARTITION_MAPPING = {
        'A': '上冲',
        'B': '中模',
        'C': '下冲',
        'D': '芯棒',
        'E': '整形'
    }

    mold_sets_data = []
    for mold_set in mold_sets.object_list:
        translated_partitions = {}
        for partition, quantity in mold_set.partitions.items():
            chinese_name = PARTITION_MAPPING.get(partition, '未知分区')
            if quantity > 0:
                translated_partitions[chinese_name] = quantity
        mold_sets_data.append({
            'id': mold_set.id,
            'code': mold_set.code,
            'name': mold_set.name,
            'location': mold_set.location,
            'partitions': translated_partitions,  # 使用翻译后的分区
            'available_sets': mold_set.available_sets,
            'warning_threshold': mold_set.warning_threshold,
            'status': mold_set.status,
            'person_in_charge': mold_set.person_in_charge,
        })

    context['mold_sets_data'] = mold_sets_data

    return render(request, 'pages/apps/datatables.html', context)

def create_module(request, mold_set_id):
    mold_set = get_object_or_404(MoldSet, id=mold_set_id)

    if request.method == 'POST':
        location_code = request.POST.get('location_code')
        module_status = request.POST.get('module_status')
        outbound_time = request.POST.get('outbound_time', None)
        lender = request.POST.get('lender', '')

        # 获取现有模块的编号
        existing_modules = MoldModule.objects.filter(mold_set=mold_set, location_code=location_code)
        existing_numbers = set()
        for module in existing_modules:
            parts = module.unique_code.split('-')
            if len(parts) >= 3:
                try:
                    number = int(parts[2])
                    existing_numbers.add(number)
                except ValueError:
                    pass
        # 查找未使用的最小正整数
        number = 1
        while number in existing_numbers:
            number += 1
        formatted_number = f"{number:02}"
        unique_code = f"{mold_set.code}-{location_code}-{formatted_number}"
        # unique_code = f"{mold_set.code}-{location_code}-{number}"

        # 创建模块
        module = MoldModule.objects.create(
            location_code=location_code,
            unique_code=unique_code,
            outbound_time=outbound_time if outbound_time else None,
            lender=lender,
            module_status=module_status,
            mold_set=mold_set,
        )

        # 使用 module_code 重定向到 view_module
        return redirect('view_module', module_code=mold_set.code)

    return render(request, 'molds/view_module.html', {'mold_set': mold_set})

# 编辑模块视图
def edit_module(request, module_id):
    module = get_object_or_404(MoldModule, id=module_id)
    
    if request.method == 'POST':
        module.module_status = request.POST.get('module_status')
        module.outbound_time = request.POST.get('outbound_time')
        module.lender = request.POST.get('lender')
        module.save()
        return redirect(reverse('view_module', args=[module.mold_set.code]))

    return render(request, 'molds/edit_module.html', {'module': module})

# 删除模块视图
def delete_module(request, module_id):
    module = get_object_or_404(MoldModule, id=module_id)
    
    if request.method == 'POST':
        module.delete()
        return redirect(reverse('view_module', args=[module.mold_set.code]))

    return render(request, 'molds/delete_module.html', {'module': module})

@login_required(login_url='/accounts/login/basic-login/')
def post_request_handling(request, form):
    form.save()
    return redirect(request.META.get('HTTP_REFERER'))

@login_required(login_url='/accounts/login/basic-login/')
def delete(request, id):
    MoldSet.objects.get(id=id).delete()
    return redirect(request.META.get('HTTP_REFERER'))

@login_required(login_url='/accounts/login/basic-login/')
def update(request, id):
    mold_set = get_object_or_404(MoldSet, id=id)
    if request.method == 'POST':
        # 注意这里不再用 request.POST，而是手动解析 JSON
        data = json.loads(request.body.decode('utf-8'))
        for attribute, value in data.items():
            setattr(mold_set, attribute, value)

        # Check for code uniqueness
        if MoldSet.objects.filter(code=mold_set.code).exclude(id=mold_set.id).exists():
            error_message = '该模具套装编号已存在，请选择其他编号。'
            return JsonResponse({'success': False, 'error_message': error_message})
        else:
            mold_set.save()
            return JsonResponse({'success': True})
    else:
        return JsonResponse({'success': False, 'error_message': '无效的请求方式。'})

@login_required
def update_all_status(request):
    if request.method == 'POST':
        all_mold_sets = MoldSet.objects.all()
        for mold_set in all_mold_sets:
            mold_set.save()  # save() 方法会自动更新 status
        return redirect(request.META.get('HTTP_REFERER'))

# Export as CSV
class ExportCSVView(View):
    def get(self, request):
        db_field_names = [field.name for field in MoldSet._meta.get_fields()]
        fields = []
        show_fields = HideShowFilter.objects.filter(value=False, parent=ModelChoices.MOLDSET)
        for field in show_fields:
            fields.append(field.key)

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="mold_sets.csv"'

        writer = csv.writer(response)
        writer.writerow(fields) 

        filter_string = {}
        filter_instance = ModelFilter.objects.filter(parent=ModelChoices.MOLDSET)
        for filter_data in filter_instance:
            filter_string[f'{filter_data.key}__icontains'] = filter_data.value

        order_by = request.GET.get('order_by', 'id')
        queryset = MoldSet.objects.filter(**filter_string).order_by(order_by)

        for mold_set in queryset:
            row_data = [getattr(mold_set, field) for field in fields]
            writer.writerow(row_data)

        return response