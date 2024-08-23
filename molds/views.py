from datetime import datetime, timezone
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordChangeView, PasswordResetConfirmView

from molds.templatetags.utils import JsonResponse
from .forms import RegistrationForm, LoginForm, UserPasswordResetForm, UserSetPasswordForm, UserPasswordChangeForm
from django.contrib.auth import logout
from .models import *
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.core.paginator import Paginator

def default(request):
    context = {
        'parent': 'login',
        'segment': 'default'
    }
    return render(request, 'pages/dashboards/default.html', context)

def dashboard_view(request):
    # 获取MoldSet中status为enough和not_enough的比例
    moldset_status_data = MoldSet.objects.values('status').annotate(count=models.Count('status'))
    
    # 获取MoldSet中status为not_enough的name, code, available_sets和warning_threshold
    not_enough_molds = []
    for mold in MoldSet.objects.filter(status='not_enough'):
        # 获取原始的 missing_partitions 列表
        raw_missing_partitions = mold.missing_partitions.split(', ')
        # 将原始的 missing_partitions 转换为可读的标签
        converted_missing_partitions = convert_location_codes(raw_missing_partitions, mold)
        
        not_enough_molds.append({
            'name': mold.name,
            'code': mold.code,
            'available_sets': mold.available_sets,
            'warning_threshold': mold.warning_threshold,
            'missing_partitions': ', '.join(converted_missing_partitions)  # 使用转换后的标签
        })
        print('Converted missing_partitions:', ', '.join(converted_missing_partitions))
    
    # 获取MoldModule中所有module_status的占比
    moldmodule_status_data = MoldModule.objects.values('module_status').annotate(count=models.Count('module_status'))
    
    context = {
        'moldset_status_data': list(moldset_status_data),  # 将QuerySet转换为列表以便JSON序列化
        'not_enough_molds': not_enough_molds,  # 传递手动计算后的数据
        'moldmodule_status_data': list(moldmodule_status_data),  # 同上
    }
    
    return render(request, 'pages/dashboards/default.html', context)

def create_moldset(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        warning_threshold = int(request.POST.get('warning_threshold'))
        person_in_charge = request.POST.get('person_in_charge')
        location = request.POST.get('location')

        partitions = {
            'A': int(request.POST.get('partition_a', 0)),
            'B': int(request.POST.get('partition_b', 0)),
            'C': int(request.POST.get('partition_c', 0)),
            'D': int(request.POST.get('partition_d', 0)),
            'E': int(request.POST.get('partition_e', 0)),
        }

        moldset = MoldSet.objects.create(
            name=name,
            code=code,
            warning_threshold=warning_threshold,
            person_in_charge=person_in_charge,
            location=location,
            partitions=partitions,
        )
        
        # # 根据 partitions 生成 MoldModule
        # for location_code, quantity in partitions.items():
        #     for i in range(1, quantity + 1):
        #         unique_code = f"{moldset.code}-{location_code}{chr(64+i)}"
        #         MoldModule.objects.create(
        #             mold_set=moldset,
        #             location_code=location_code,
        #             unique_code=unique_code,
        #             module_status='available'
        #         )

        return redirect('mold_management')

@login_required
def view_module(request, module_code):
    mold_set = get_object_or_404(MoldSet, code=module_code)
    modules = MoldModule.objects.filter(mold_set=mold_set)

    # 生成位置标签
    location_labels = generate_location_labels(modules)

    # 获取最新的操作记录的时间戳，并格式化为字符串
    latest_operation = OperationRecord.objects.filter(mold=mold_set).order_by('-operation_time').first()
    latest_operation_time = latest_operation.operation_time.strftime('%Y-%m-%d %H:%M:%S') if latest_operation else None

    module_list = []
    for module in modules:
        location_label = get_location_label(module.id, location_labels)

        # 计算待出库时长，以小时为单位，保留1位小数
        if module.outbound_time:
            if module.confirmed_outbound_time:
                waiting_time = module.confirmed_outbound_time - module.outbound_time
            else:
                waiting_time = timezone.now() - module.outbound_time
            waiting_hours = round(waiting_time.total_seconds() / 3600, 1)
        else:
            waiting_hours = None

        module_list.append({
            'id': module.id,
            'location_label': location_label,
            'unique_code': module.unique_code,
            'outbound_time': module.outbound_time,
            'inbound_time': module.inbound_time,
            'confirmed_outbound_time': module.confirmed_outbound_time,
            'lender': module.lender if module.lender else '--',
            'module_status': module.get_module_status_display(),
            'waiting_hours': f"{waiting_hours} 小时" if waiting_hours is not None else '--'
        })

    location_options = []
    for key, value in mold_set.partitions.items():
        for i in range(1, value + 1):
            # 生成完整的 location_code 和标签
            location_code = f"{key}{chr(64+i)}"
            label = get_location_label(location_code, location_labels)
            location_options.append((location_code, label))

    context = {
        'mold_set': mold_set,
        'modules': module_list,
        'location_options': location_options,
        'latest_operation_time': latest_operation_time
    }

    return render(request, 'molds/view_module.html', context)

@login_required
def check_need_refresh(request, mold_set_id):
    mold_set = get_object_or_404(MoldSet, id=mold_set_id)
    bool_value = mold_set.need_refresh
    if mold_set.need_refresh:
        mold_set.need_refresh = False
        mold_set.save()
    return JsonResponse({'need_refresh': bool_value})

def employee_operations(request):
    # 获取所有操作记录，按操作时间降序排列
    operation_records = OperationRecord.objects.all().order_by('-operation_time')
    pending_operations = operation_records.filter(status='待确认')  # 仅筛选待确认的操作

    # 分页设置，每页25条记录
    paginator_pending = Paginator(pending_operations, 25)
    paginator_all = Paginator(operation_records, 25)

    # 获取当前页码
    page_number_pending = request.GET.get('page_pending', 1)
    page_number_all = request.GET.get('page_all', 1)

    # 获取指定页的数据
    pending_operations_page = paginator_pending.get_page(page_number_pending)
    all_operations_page = paginator_all.get_page(page_number_all)

    # 处理待确认操作数据
    pending_operation_data = []
    for record in pending_operations_page:
        operation_type = record.get_operation_type_display()
        operation_time = record.operation_time.strftime('%Y年%m月%d日 %I:%M %p')

        if record.operation_type == 'outbound':
            if record.confirmed_outbound_time:
                waiting_time = record.confirmed_outbound_time - record.operation_time
            else:
                waiting_time = timezone.now() - record.operation_time

            waiting_hours = round(waiting_time.total_seconds() / 3600, 1)
            waiting_hours_str = f"{waiting_hours} 小时"
            lender = record.lender
            status = record.status
            confirmed_outbound_time = record.confirmed_outbound_time.strftime('%Y年%m月%d日 %I:%M %p') if record.confirmed_outbound_time else '--'
            show_confirm_button = record.status == '待确认'
        else:
            waiting_hours_str = '--'
            lender = '--'
            status = '--'
            confirmed_outbound_time = '--'
            show_confirm_button = False

        pending_operation_data.append({
            'record': record,
            'operation_time': operation_time,
            'operation_type': operation_type,
            'waiting_hours': waiting_hours_str,
            'lender': lender,
            'status': status,
            'confirmed_outbound_time': confirmed_outbound_time,
            'show_confirm_button': show_confirm_button
        })

    # 处理所有操作数据
    all_operation_data = []
    for record in all_operations_page:
        operation_type = record.get_operation_type_display()
        operation_time = record.operation_time.strftime('%Y年%m月%d日 %I:%M %p')

        if record.operation_type == 'outbound':
            if record.confirmed_outbound_time:
                waiting_time = record.confirmed_outbound_time - record.operation_time
            else:
                waiting_time = timezone.now() - record.operation_time

            waiting_hours = round(waiting_time.total_seconds() / 3600, 1)
            waiting_hours_str = f"{waiting_hours} 小时"
            lender = record.lender
            status = record.status
            confirmed_outbound_time = record.confirmed_outbound_time.strftime('%Y年%m月%d日 %I:%M %p') if record.confirmed_outbound_time else '--'
            show_confirm_button = record.status == '待确认'
        else:
            waiting_hours_str = '--'
            lender = '--'
            status = '--'
            confirmed_outbound_time = '--'
            show_confirm_button = False

        all_operation_data.append({
            'record': record,
            'operation_time': operation_time,
            'operation_type': operation_type,
            'waiting_hours': waiting_hours_str,
            'lender': lender,
            'status': status,
            'confirmed_outbound_time': confirmed_outbound_time,
            'show_confirm_button': show_confirm_button
        })

    context = {
        'pending_operation_data': pending_operation_data,
        'all_operation_data': all_operation_data,
        'pending_operations_page': pending_operations_page,
        'all_operations_page': all_operations_page,
    }
    return render(request, 'molds/employee_operations.html', context)

@login_required
def inbound_operation(request):
    if request.method == 'POST':
        mold_set_code = request.POST['mold_set_code']
        module_ids = request.POST.getlist('modules')
        
        mold_set = MoldSet.objects.get(code=mold_set_code)
        modules = MoldModule.objects.filter(id__in=module_ids)
        
        # 创建操作记录并关联多个模块
        operation_record = OperationRecord.objects.create(
            operation_type='inbound',
            operator=request.user,
            mold=mold_set,
            status='已入库'
        )
        operation_record.mold_modules.set(modules)  # 设置关联的多个模块
        
        # 更新模块状态为 'available' 并设置入库时间
        for module in modules:
            module.module_status = 'available'
            module.inbound_time = timezone.now()
            module.save()

        mold_set.need_refresh = True
        mold_set.save()
        
        return redirect('employee_operations')

@login_required
def outbound_operation(request):
    if request.method == 'POST':
        mold_set_code = request.POST['mold_set_code']
        module_ids = request.POST.getlist('modules')
        lender = request.POST['lender']
        
        mold_set = MoldSet.objects.get(code=mold_set_code)
        modules = MoldModule.objects.filter(id__in=module_ids, module_status='available')
        
        # 创建操作记录并关联多个模块
        operation_record = OperationRecord.objects.create(
            operation_type='outbound',
            operator=request.user,
            mold=mold_set,
            lender=lender,
            status='待确认'  # 初始状态为待确认
        )
        operation_record.mold_modules.set(modules)  # 设置关联的多个模块
        
        # 更新模块状态为 'pending' 并设置出库时间和出借人
        for module in modules:
            module.module_status = 'pending'
            module.outbound_time = timezone.now()
            module.lender = lender
            module.save()

        mold_set.need_refresh = True
        mold_set.save()
        
        return redirect('employee_operations')
    
@login_required
def get_inbound_modules(request, mold_set_code):
    try:
        mold_set = MoldSet.objects.get(code=mold_set_code)
        modules = MoldModule.objects.filter(mold_set=mold_set).exclude(module_status__in=['available', 'pending']).order_by('unique_code')

        # 生成位置标签
        location_labels = generate_location_labels(modules)

        module_data = []
        for module in modules:
            location_label = location_labels.get(module.id, "未知位置")
            formatted_unique_code = f"{location_label}: {module.unique_code}"
            module_data.append({'id': module.id, 'unique_code': formatted_unique_code})

        return JsonResponse({'modules': module_data})
    except MoldSet.DoesNotExist:
        return JsonResponse({'modules': []})

@login_required
def get_outbound_modules(request, mold_set_code):
    try:
        mold_set = MoldSet.objects.get(code=mold_set_code)
        modules = MoldModule.objects.filter(mold_set=mold_set, module_status='available').order_by('unique_code')

        # 生成位置标签
        location_labels = generate_location_labels(modules)

        module_data = []
        for module in modules:
            location_label = location_labels.get(module.id, "未知位置")
            formatted_unique_code = f"{location_label}: {module.unique_code}"
            module_data.append({'id': module.id, 'unique_code': formatted_unique_code})

        return JsonResponse({'modules': module_data})
    except MoldSet.DoesNotExist:
        return JsonResponse({'modules': []})

@login_required
def confirm_outbound(request, operation_id):
    operation_record = get_object_or_404(OperationRecord, id=operation_id)
    mold_set = operation_record.mold

    if operation_record.status == '待确认':
        # 更新所有相关模块的状态为 'outbound' 并设置确认出库时间
        mold_modules = operation_record.mold_modules.all()
        for module in mold_modules:
            module.module_status = 'outbound'
            module.confirmed_outbound_time = timezone.now()
            module.outbound_time = operation_record.operation_time
            module.lender = operation_record.lender
            module.save()

        # 更新操作记录的状态和确认出库时间
        operation_record.status = '已出库'
        operation_record.confirmed_outbound_time = timezone.now()
        operation_record.save()

    mold_set.need_refresh = True
    mold_set.save()

    return redirect('employee_operations')

@login_required
def cancel_outbound(request, operation_id):
    operation_record = get_object_or_404(OperationRecord, id=operation_id)
    mold_set = operation_record.mold

    if operation_record.status == '待确认':
        # 更新所有相关模块的状态为 'available'
        mold_modules = operation_record.mold_modules.all()
        for module in mold_modules:
            module.module_status = 'available'
            module.confirmed_outbound_time = None
            module.outbound_time = None
            module.lender = None
            module.save()

        # 更新操作记录的状态为 '已取消'
        operation_record.status = '已取消'
        operation_record.confirmed_outbound_time = None
        operation_record.save()

    mold_set.need_refresh = True
    mold_set.save()

    return redirect('employee_operations')

@login_required
def damage_report_operation(request):
    if request.method == 'POST':
        mold_set_code = request.POST['mold_set_code']
        module_ids = request.POST.getlist('modules')
        
        mold_set = MoldSet.objects.get(code=mold_set_code)
        modules = MoldModule.objects.filter(id__in=module_ids)
        
        # 创建操作记录并关联多个模块
        operation_record = OperationRecord.objects.create(
            operation_type='damage_report',
            operator=request.user,
            mold=mold_set,
            status='报损'
        )
        operation_record.mold_modules.set(modules)  # 设置关联的多个模块
        
        # 更新模块状态为 'damaged'
        modules.update(module_status='damaged')
        
        # 更新 mold_set 的 need_refresh 属性为 True
        mold_set.need_refresh = True
        mold_set.save()
        
        return redirect('employee_operations')

@login_required
def get_damage_modules(request, mold_set_code):
    try:
        mold_set = MoldSet.objects.get(code=mold_set_code)
        modules = MoldModule.objects.filter(mold_set=mold_set).order_by('unique_code')

        # 生成位置标签
        location_labels = generate_location_labels(modules)

        module_data = []
        for module in modules:
            location_label = location_labels.get(module.id, "未知位置")
            formatted_unique_code = f"{location_label}: {module.unique_code}"
            module_data.append({'id': module.id, 'unique_code': formatted_unique_code})

        return JsonResponse({'modules': module_data})
    except MoldSet.DoesNotExist:
        return JsonResponse({'modules': []})
    
def generate_location_labels(modules):
    # 获取第一个模块所属的 MoldSet
    if not modules:
        return {}

    mold_set = modules[0].mold_set  # 假设所有模块都属于同一个 MoldSet

    # 获取 MoldSet 的分区信息
    partitions = mold_set.partitions

    # 分区代号和名称的映射，用于非A前缀的模块
    partition_labels = {
        'A': ['上外', '上内', '上冲'],
        'B': '中模',
        'C': '下冲',
        'D': '芯棒',
        'E': '整形'
    }

    location_labels = {}
    for module in modules:
        location_code = module.location_code
        if len(location_code) >= 2:
            location_prefix = location_code[0]
            position_number = ord(location_code[1]) - 64  # 将 'A' 转换为 1, 'B' 转换为 2, 等

            if location_prefix == 'A':
                # 对于A位置的模块，使用MoldSet的partitions进行特殊逻辑处理
                if partitions.get('A', 0) == 1:
                    location_label = '上冲'
                elif position_number == 1:
                    location_label = '上外'
                elif position_number == 2:
                    location_label = '上内'
                else:
                    location_label = f"上冲{position_number}"
            else:
                # 对于其他前缀的模块，使用原有的逻辑生成标签
                location_label = f"{partition_labels.get(location_prefix, '')}{position_number}"
        else:
            location_label = "未知位置"
        
        location_labels[module.id] = location_label

    return location_labels

def convert_location_codes(missing_partitions, mold_set):
    # 获取 MoldSet 的分区信息
    partitions = mold_set.partitions

    # 分区代号和名称的映射，用于非A前缀的模块
    partition_labels = {
        'A': ['上外', '上内', '上冲'],
        'B': '中模',
        'C': '下冲',
        'D': '芯棒',
        'E': '整形'
    }

    converted_labels = []
    for location_code in missing_partitions:
        if len(location_code) >= 2:
            location_prefix = location_code[0]
            position_number = ord(location_code[1]) - 64  # 将 'A' 转换为 1, 'B' 转换为 2, 等

            if location_prefix == 'A':
                # 对于A位置的模块，使用MoldSet的partitions进行特殊逻辑处理
                if partitions.get('A', 0) == 1:
                    location_label = '上冲'
                elif position_number == 1:
                    location_label = '上外'
                elif position_number == 2:
                    location_label = '上内'
                else:
                    location_label = f"上冲{position_number}"
            else:
                # 对于其他前缀的模块，使用原有的逻辑生成标签
                location_label = f"{partition_labels.get(location_prefix, '')}{position_number}"
        else:
            location_label = "未知位置"

        converted_labels.append(location_label)
    
    return converted_labels

def get_location_label(module_id, location_labels):
    return location_labels.get(module_id, "未知位置")

# Authentication -> Register
def basic_register(request):
    return handle_register(request, 'accounts/signup/basic.html', 'basic-login')

def cover_register(request):
    return handle_register(request, 'accounts/signup/cover.html', 'cover-login')

def illustration_register(request):
    return handle_register(request, 'accounts/signup/illustration.html', 'illustration-login')

def handle_register(request, template_name, redirect_name):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect(f'/accounts/login/{redirect_name}/')
    else:
        form = RegistrationForm()

    context = {'form': form}
    return render(request, template_name, context)

# Authentication -> Login
class BasicLoginView(LoginView):
    template_name = 'accounts/signin/basic.html'
    form_class = LoginForm

class CoverLoginView(LoginView):
    template_name = 'accounts/signin/cover.html'
    form_class = LoginForm

class IllustrationLoginView(LoginView):
    template_name = 'accounts/signin/illustration.html'
    form_class = LoginForm

# Authentication -> Reset
class BasicResetView(PasswordResetView):
    template_name = 'accounts/reset/basic.html'
    form_class = UserPasswordResetForm

class CoverResetView(PasswordResetView):
    template_name = 'accounts/reset/cover.html'
    form_class = UserPasswordResetForm

class IllustrationResetView(PasswordResetView):
    template_name = 'accounts/reset/illustration.html'
    form_class = UserPasswordResetForm

class UserPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/reset-confirm/basic.html'
    form_class = UserSetPasswordForm

class UserPasswordChangeView(PasswordChangeView):
    template_name = 'accounts/change/basic.html'
    form_class = UserPasswordChangeForm

# Authentication -> Lock
def basic_lock(request):
    return render(request, 'accounts/lock/basic.html')

def cover_lock(request):
    return render(request, 'accounts/lock/cover.html')

def illustration_lock(request):
    return render(request, 'accounts/lock/illustration.html')

# Authentication -> Verification
def basic_verification(request):
    return render(request, 'accounts/verification/basic.html')

def cover_verification(request):
    return render(request, 'accounts/verification/cover.html')

def illustration_verification(request):
    return render(request, 'accounts/verification/illustration.html')

# Error Handling
def error_404(request, exception=None):
    return render(request, 'accounts/error/404.html')

def error_500(request, exception=None):
    return render(request, 'accounts/error/500.html')

def logout_view(request):
    logout(request)
    return redirect('basic_login')
