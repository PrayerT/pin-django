from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from .models import Check
from molds.models import MoldSet

def check_list(request):
    checks = Check.objects.all()
    return render(request, 'check/check_list.html', {'checks': checks})

def check_detail(request, check_id):
    check = get_object_or_404(Check, id=check_id)
    return render(request, 'check/check_detail.html', {'check': check})

def check_create(request, mold_set_code):
    if request.method == 'POST':
        mold_set = get_object_or_404(MoldSet, code=mold_set_code)
        # 获取前端上传的检查数据
        actual_hardness = request.POST.getlist('actual_hardness')
        actual_tooth_resistance = request.POST.getlist('actual_tooth_resistance')
        outer_diameter = request.POST.getlist('outer_diameter')
        inner_diameter = request.POST.getlist('inner_diameter')
        remarks = request.POST.get('remarks', '')
        qualified = request.POST.get('qualified') == 'true'  # 获取是否合格的状态

        # 创建 Check 实例
        Check.objects.create(
            code=mold_set,
            actual_hardness=actual_hardness,
            actual_tooth_resistance=actual_tooth_resistance,
            outer_diameter=outer_diameter,
            inner_diameter=inner_diameter,
            remarks=remarks,
            qualified=qualified
        )

        return JsonResponse({'status': 'success'})
    return render(request, 'check/check_create.html')