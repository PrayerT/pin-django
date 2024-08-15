import json
import csv
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from .table_forms import MoldSetForm
from .models import MoldSet
from .table_models import ModelChoices, PageItems, HideShowFilter, ModelFilter
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.views import View
from .table_utils import product_filter

# 创建或更新过滤条件
def create_filter(request):
    if request.method == "POST":
        keys = request.POST.getlist('key')
        values = request.POST.getlist('value')
        for i in range(len(keys)):
            key = keys[i]
            value = values[i]

            ModelFilter.objects.update_or_create(
                parent=ModelChoices.MOLDSET,
                key=key,
                defaults={'value': value}
            )

        return redirect(reverse('table_datatables'))

# 处理分页项数的函数
def create_page_items(request):
    if request.method == 'POST':
        items = request.POST.get('items')
        page_items, created = PageItems.objects.update_or_create(
            parent=ModelChoices.MOLDSET,
            defaults={'items_per_page':items}
        )
        return redirect(reverse('table_datatables'))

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

        response_data = {'message': 'Model updated successfully'}
        return JsonResponse(response_data)

    return JsonResponse({'error': 'Invalid request'}, status=400)

# 删除过滤条件
def delete_filter(request, id):
    filter_instance = ModelFilter.objects.get(id=id, parent=ModelChoices.MOLDSET)
    filter_instance.delete()
    return redirect(reverse('table_datatables'))

def table_datatables(request):
    db_field_names = [field.name for field in MoldSet._meta.get_fields()]

    # hide show column
    field_names = []
    for field_name in db_field_names:
        fields, created = HideShowFilter.objects.get_or_create(key=field_name, parent=ModelChoices.MOLDSET)
        field_names.append(fields)

    # model filter
    filter_string = {}
    filter_instance = ModelFilter.objects.filter(parent=ModelChoices.MOLDSET)
    for filter_data in filter_instance:
        filter_string[f'{filter_data.key}__icontains'] = filter_data.value

    order_by = request.GET.get('order_by', 'id')
    queryset = MoldSet.objects.filter(**filter_string).order_by(order_by)

    queryset = product_filter(request, queryset, db_field_names)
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
        return redirect(reverse('table_datatables'))
    except EmptyPage:
        return redirect(reverse('table_datatables'))

    # submit data
    if request.method == 'POST':
        form = MoldSetForm(request.POST)
        if form.is_valid():
            return post_request_handling(request, form)
    
    read_only_fields = ('id', )

    context = {
        'segment'  : 'tables',
        'parent'   : 'apps',
        'form'     : form,
        'mold_sets': mold_sets,
        'total_items': MoldSet.objects.count(),
        'db_field_names': db_field_names,
        'field_names': field_names,
        'filter_instance': filter_instance,
        'read_only_fields': read_only_fields,
        'items': items
    }
    
    return render(request, 'pages/apps/table_datatables.html', context)

@login_required(login_url='/accounts/login-v1/')
def post_request_handling(request, form):
    form.save()
    return redirect(request.META.get('HTTP_REFERER'))

@login_required(login_url='/accounts/login-v1/')
def delete(request, id):
    mold_set = MoldSet.objects.get(id=id)
    mold_set.delete()
    return redirect(request.META.get('HTTP_REFERER'))

@login_required(login_url='/accounts/login-v1/')
def update(request, id):
    mold_set = MoldSet.objects.get(id=id)
    if request.method == 'POST':
        for attribute, value in request.POST.items():
            if attribute == 'csrfmiddlewaretoken':
                continue

            if getattr(mold_set, attribute, value) is not None:
                setattr(mold_set, attribute, value)
        
        mold_set.save()

    return redirect(request.META.get('HTTP_REFERER'))

class ExportCSVView(View):
    def get(self, request):
        # 获取所有字段名
        db_field_names = [field.name for field in MoldSet._meta.get_fields()]
        
        # 处理隐藏的字段
        fields = []
        hide_show_filters = HideShowFilter.objects.filter(value=False, parent=ModelChoices.MOLDSET)
        hidden_fields = [filter.key for filter in hide_show_filters]

        # 只添加没有隐藏的字段
        for field in db_field_names:
            if field not in hidden_fields:
                fields.append(field)

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="mold_sets.csv"'

        writer = csv.writer(response)
        writer.writerow(fields)  # 写入表头

        # 处理过滤器
        filter_string = {}
        filter_instance = ModelFilter.objects.filter(parent=ModelChoices.MOLDSET)
        for filter_data in filter_instance:
            filter_string[f'{filter_data.key}__icontains'] = filter_data.value

        order_by = request.GET.get('order_by', 'id')
        queryset = MoldSet.objects.filter(**filter_string).order_by(order_by)

        queryset = product_filter(request, queryset, db_field_names)

        for mold_set in queryset:
            row_data = [getattr(mold_set, field) for field in fields]
            writer.writerow(row_data)

        return response