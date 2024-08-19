from datetime import datetime, timezone
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordChangeView, PasswordResetConfirmView

from molds.templatetags.utils import JsonResponse
from .forms import RegistrationForm, LoginForm, UserPasswordResetForm, UserSetPasswordForm, UserPasswordChangeForm
from django.contrib.auth import logout
from .models import *
from django.contrib.auth.decorators import login_required
from django.utils import timezone

def default(request):
    context = {
        'parent': 'login',
        'segment': 'default'
    }
    return render(request, 'pages/dashboards/default.html', context)

def dashboard_view(request):
    # 获取MoldSet中status为enough和not_enough的比例
    moldset_status_data = MoldSet.objects.values('status').annotate(count=models.Count('status'))
    
    # 获取MoldSet中status为not_enough的name和code
    not_enough_molds = MoldSet.objects.filter(status='not_enough').values('name', 'code')
    
    # 获取MoldModule中所有module_status的占比
    moldmodule_status_data = MoldModule.objects.values('module_status').annotate(count=models.Count('module_status'))
    
    context = {
        'moldset_status_data': moldset_status_data,
        'not_enough_molds': not_enough_molds,
        'moldmodule_status_data': moldmodule_status_data,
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
        
        # 根据 partitions 生成 MoldModule
        for location_code, quantity in partitions.items():
            for i in range(1, quantity + 1):
                unique_code = f"{moldset.code}-{location_code}{chr(64+i)}"
                MoldModule.objects.create(
                    mold_set=moldset,
                    location_code=location_code,
                    unique_code=unique_code,
                    module_status='available'
                )

        return redirect('mold_management')

def view_module(request, module_code):
    mold_set = get_object_or_404(MoldSet, code=module_code)
    modules = MoldModule.objects.filter(mold_set=mold_set)
    
    # 分区代号和名称的映射
    partition_labels = {
        'A': '上冲',
        'B': '中模',
        'C': '下冲',
        'D': '芯棒',
        'E': '整形'
    }

    module_list = []
    for module in modules:
        if len(module.location_code) >= 2:
            location_prefix = module.location_code[0]  # 获取位置代号的前缀，如 'A', 'B', 等
            position_number = ord(module.location_code[1]) - 64  # 将 'A' 转换为 1, 'B' 转换为 2, 等
            location_label = f"{partition_labels.get(location_prefix, '')}{position_number}"
        else:
            location_label = "未知位置"  # 或者使用其他默认值

        module_list.append({
            'id': module.id,
            'location_label': location_label,
            'unique_code': module.unique_code,
            'outbound_time': module.outbound_time,
            'inbound_time': module.inbound_time,
            'lender': module.lender,
            'module_status': module.module_status
        })

    location_options = []
    for key, value in mold_set.partitions.items():
        for i in range(1, value + 1):
            # 生成完整的 location_code 和标签
            location_code = f"{key}{chr(64+i)}"
            label = f"{partition_labels[key]}{i}"
            location_options.append((location_code, label))

    context = {
        'mold_set': mold_set,
        'modules': module_list,
        'location_options': location_options
    }

    return render(request, 'molds/view_module.html', context)

def employee_operations(request):
    operation_records = OperationRecord.objects.all().order_by('-operation_time')  # 按操作时间降序排列
    
    operation_data = []
    for record in operation_records:
        if record.operation_type == 'outbound':
            if record.confirmed_outbound_time:
                waiting_time = record.confirmed_outbound_time - record.operation_time
            else:
                waiting_time = timezone.now() - record.operation_time
            
            waiting_hours = waiting_time.total_seconds() / 3600
            lender = record.lender
            status = record.status
            confirmed_outbound_time = record.confirmed_outbound_time
            show_confirm_button = record.status == '待确认'
        else:
            waiting_hours = '--'
            lender = '--'
            status = '--'
            confirmed_outbound_time = '--'
            show_confirm_button = False  # 仅当操作类型为outbound时才可能显示确认按钮

        operation_data.append({
            'record': record,
            'waiting_hours': waiting_hours,
            'lender': lender,
            'status': status,
            'confirmed_outbound_time': confirmed_outbound_time,
            'show_confirm_button': show_confirm_button
        })

    context = {
        'operation_data': operation_data,
    }
    return render(request, 'molds/employee_operations.html', context)

@login_required
def inbound_operation(request):
    if request.method == 'POST':
        mold_set_code = request.POST['mold_set_code']
        module_ids = request.POST.getlist('modules')
        
        mold_set = MoldSet.objects.get(code=mold_set_code)
        modules = MoldModule.objects.filter(id__in=module_ids)
        
        for module in modules:
            # 创建操作记录
            OperationRecord.objects.create(
                operation_type='inbound',
                operator=request.user,
                mold=mold_set,
                mold_module=module,
                status='待确认'  # 示例状态
            )
            # 更新模块状态为 'available'
            module.module_status = 'available'
            module.save()
            
        return redirect('employee_operations')

@login_required
def outbound_operation(request):
    if request.method == 'POST':
        mold_set_id = request.POST['mold_set']
        module_ids = request.POST.getlist('modules')
        
        mold_set = MoldSet.objects.get(id=mold_set_id)
        modules = MoldModule.objects.filter(id__in=module_ids)
        
        for module in modules:
            OperationRecord.objects.create(
                operation_type='outbound',
                operator=request.user,
                mold=mold_set,
                mold_module=module,
                status='待确认'  # Example status
            )
        return redirect('employee_operations')
    
@login_required
def confirm_outbound(request, operation_id):
    operation_record = get_object_or_404(OperationRecord, id=operation_id)

    if operation_record.status == '待确认':
        # 更新所有相关模块的状态为 '已出库'
        mold_module = operation_record.mold_module
        mold_module.module_status = '已出库'
        mold_module.save()

        # 更新操作记录的状态和确认出库时间
        operation_record.status = '已出库'
        operation_record.confirmed_outbound_time = timezone.now()
        operation_record.save()

    return redirect('employee_operations')

@login_required
def damage_report_operation(request):
    if request.method == 'POST':
        mold_set_id = request.POST['mold_set']
        module_ids = request.POST.getlist('modules')
        
        mold_set = MoldSet.objects.get(id=mold_set_id)
        modules = MoldModule.objects.filter(id__in=module_ids)
        
        for module in modules:
            OperationRecord.objects.create(
                operation_type='damage_report',
                operator=request.user,
                mold=mold_set,
                mold_module=module,
                status='待确认'  # Example status
            )
        return redirect('employee_operations')

@login_required
def get_module_locations(request, mold_set_code):
    try:
        mold_set = MoldSet.objects.get(code=mold_set_code)
        modules = MoldModule.objects.filter(mold_set=mold_set)

        # 分区代号和名称的映射
        partition_labels = {
            'A': '上冲',
            'B': '中模',
            'C': '下冲',
            'D': '芯棒',
            'E': '整形'
        }

        locations = []
        for module in modules:
            if len(module.location_code) >= 2:
                location_prefix = module.location_code[0]  # 获取位置代号的前缀，如 'A', 'B', 等
                position_number = ord(module.location_code[1]) - 64  # 将 'A' 转换为 1, 'B' 转换为 2, 等
                location_label = f"{partition_labels.get(location_prefix, '')}{position_number}"
                locations.append((location_prefix, position_number, location_label))
            else:
                locations.append(("未知", 0, "未知位置"))  # 或者使用其他默认值

        # 按 location_prefix 和 position_number 进行排序
        locations.sort(key=lambda x: (x[0], x[1]))

        # 提取排序后的 location_label
        sorted_locations = [loc[2] for loc in locations]

        return JsonResponse({'locations': sorted_locations})
    except MoldSet.DoesNotExist:
        return JsonResponse({'locations': []})

@login_required
def get_modules(request, mold_set_code, location):
    try:
        mold_set = MoldSet.objects.get(code=mold_set_code)

        # 分区代号和名称的映射
        partition_labels = {
            '上冲': 'A',
            '中模': 'B',
            '下冲': 'C',
            '芯棒': 'D',
            '整形': 'E'
        }

        # 解析前端传来的 location
        import re
        match = re.match(r'([^\d]+)(\d+)', location)
        if match:
            prefix_label = match.group(1)
            number = int(match.group(2))
            location_prefix = partition_labels.get(prefix_label, '')
            location_code = f"{location_prefix}{chr(64 + number)}"  # 将数字还原为字母

            # 根据还原后的 location_code 查询模块
            modules = MoldModule.objects.filter(mold_set=mold_set, location_code=location_code).exclude(module_status='available')
            module_data = [{'id': module.id, 'unique_code': module.unique_code} for module in modules]
            return JsonResponse({'modules': module_data})

        return JsonResponse({'modules': []})

    except MoldSet.DoesNotExist:
        return JsonResponse({'modules': []})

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
