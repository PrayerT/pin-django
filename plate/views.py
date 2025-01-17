from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render
from .models import Task, TaskChangeLog
import json
from molds.models import MoldSet

# View to render the Kanban page
def kanban_view(request):
    return render(request, 'plate/plate-kanban.html')

def mold_view(request):
    return render(request, 'plate/plate-mold.html')

def load_product_boards(request):
    """
    GET 请求时返回所有保存的任务数据，用于前端加载看板数据（针对生产看板）
    """
    if request.method == "GET":
        try:
            # 查询所有任务（产品看板），使用 moldset__code 替代 code 字段，使用 board_production 替代 board
            tasks_qs = Task.objects.filter(board_production__isnull=False).values(
                'moldset__code', 'needed_product_sets', 'board_production'
            )
            # 将 moldset__code 重命名为 code 便于前端使用
            tasks = []
            for t in tasks_qs:
                tasks.append({
                    "code": t["moldset__code"],
                    "needed_product_sets": t["needed_product_sets"],
                    "board": t["board_production"],
                })
            return JsonResponse({'tasks': tasks}, status=200)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Invalid request method'}, status=405)

def load_mold_boards(request):
    """
    GET 请求时返回所有保存的模具看板任务数据。
    前端可调用此接口加载模具看板数据。
    """
    if request.method == "GET":
        try:
            tasks_qs = Task.objects.filter(board_mold__isnull=False).select_related('moldset')
            tasks = []
            for t in tasks_qs:
                tasks.append({
                    "id": t.id,
                    "code": t.moldset.code,
                    "needed_product_sets": t.needed_product_sets,
                    "needed_moldsets": t.needed_moldsets,
                    "board_mold": t.board_mold,
                    "available_sets": t.moldset.available_sets,
                    "person_in_charge": t.moldset.person_in_charge
                })
            return JsonResponse({"tasks": tasks}, status=200)
        except Exception as e:
            print(e)
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Invalid request method"}, status=405)

@csrf_exempt
def save_product_changes(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            new_tasks = data.get("tasks", [])
            
            # 构造新提交数据字典，键为 (board_production, code)，值为 needed_product_sets
            new_tasks_dict = {}
            for nt in new_tasks:
                board = nt.get("board")  # 这里前端传入的 board 对应 board_production
                code = nt.get("code")
                qty = int(nt.get("needed_product_sets") or 0)
                key = (board, code)
                new_tasks_dict[key] = qty

            # 查询当前保存的产品看板任务记录，并构造字典，键为 (board_production, moldset__code)
            existing_qs = Task.objects.filter(board_production__isnull=False)
            existing_tasks_dict = {}
            for t in existing_qs:
                key = (t.board_production, t.moldset.code)
                existing_tasks_dict[key] = t.needed_product_sets

            changes = []

            # 处理新提交的数据
            for key, new_qty in new_tasks_dict.items():
                board, code = key
                if key in existing_tasks_dict:
                    old_qty = existing_tasks_dict[key]
                    if new_qty != old_qty:
                        changes.append(f"{code} 由 {old_qty} 改为 {new_qty}")
                        TaskChangeLog.objects.create(code=code, old_qty=old_qty, new_qty=new_qty)
                        # 更新时同时将 board_mold 设置为 "_priority"
                        Task.objects.filter(board_production=board, moldset__code=code).update(
                            needed_product_sets=new_qty,
                            board_mold="_priority"
                        )
                    del existing_tasks_dict[key]
                else:
                    # 根据 code 获取对应的 MoldSet 对象
                    try:
                        moldset_obj = MoldSet.objects.get(code=code)
                    except MoldSet.DoesNotExist:
                        # 如果 code 为空或模具套装不存在，则跳过此任务
                        if code:  # 只有当 code 不为空时才记录错误
                            changes.append(f"{code} 跳过（模具套装不存在）")
                        continue
                    Task.objects.create(moldset=moldset_obj, needed_product_sets=new_qty, board_production=board)
                    changes.append(f"{code} 新增数量 {new_qty}")

            # 删除数据库中存在但在新提交数据中未出现的记录
            for key, old_qty in existing_tasks_dict.items():
                board, code = key
                Task.objects.filter(board_production=board, moldset__code=code).update(board_production='deleted')
                changes.append(f"{code} 标记为 deleted（原数量 {old_qty}）")

            # 完成更新后，真正删除 production 和 mold 都是 deleted 的任务
            Task.objects.filter(board_production='deleted', board_mold='deleted').delete()

            message = "保存成功，变动信息：" + "；".join(changes) if changes else "无变动"
            return JsonResponse({"message": message}, status=200)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Invalid request method."}, status=405)

@csrf_exempt
def save_mold_changes(request):
    """
    POST 请求保存模具看板任务变更数据。
    前端提交的 JSON 格式示例：
    {
        "tasks": [
            {"code": "A001", "needed_moldsets": 5, "board_mold": "_mold1"},
            {"code": "B002", "needed_moldsets": 3, "board_mold": "_mold1"}
        ]
    }
    以 (board_mold, code) 为联合键进行比对，更新、创建或删除 Task，并记录变更。
    """
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            new_tasks = data.get("tasks", [])
            
            # 构造新提交数据字典：键为 (board_mold, code)，值为 needed_moldsets
            new_tasks_dict = {}
            for nt in new_tasks:
                board_mold = nt.get("board_mold")
                code = nt.get("code")
                qty = int(nt.get("needed_moldsets") or 0)
                key = (board_mold, code)
                new_tasks_dict[key] = qty

            # 查询数据库中当前模具看板任务数据，并构造字典
            existing_qs = Task.objects.filter(board_mold__isnull=False)
            existing_tasks_dict = {}
            for t in existing_qs:
                key = (t.board_mold, t.moldset.code)
                existing_tasks_dict[key] = t.needed_moldsets

            changes = []
            
            # 处理新提交的数据
            for key, new_qty in new_tasks_dict.items():
                board_mold, code = key
                if key in existing_tasks_dict:
                    old_qty = existing_tasks_dict[key]
                    if new_qty != old_qty:
                        changes.append(f"{code} 由 {old_qty} 改为 {new_qty}")
                        # 创建变更日志
                        TaskChangeLog.objects.create(code=code, old_qty=old_qty, new_qty=new_qty)
                        # 更新任务记录
                        Task.objects.filter(board_mold=board_mold, moldset__code=code).update(needed_moldsets=new_qty)
                    # 标记处理过的键
                    del existing_tasks_dict[key]
                else:
                    # 新增任务记录，需要先根据 code 获取对应的 MoldSet 对象
                    try:
                        moldset_obj = MoldSet.objects.get(code=code)
                    except MoldSet.DoesNotExist:
                        # 如果 code 为空或模具套装不存在，则跳过此任务
                        if code:  # 只有当 code 不为空时才记录错误
                            changes.append(f"{code} 跳过（模具套装不存在）")
                        continue
                    Task.objects.create(moldset=moldset_obj, needed_moldsets=new_qty, board_mold=board_mold)
                    changes.append(f"{code} 新增数量 {new_qty}")

            # 删除数据库中存在但不在新提交数据中的任务记录
            for key, old_qty in existing_tasks_dict.items():
                board_mold, code = key
                Task.objects.filter(board_mold=board_mold, moldset__code=code).update(board_mold='deleted')
                changes.append(f"{code} 标记为 deleted（原数量 {old_qty}）")

            # 完成更新后，真正删除 production 和 mold 都是 deleted 的任务
            Task.objects.filter(board_production='deleted', board_mold='deleted').delete()

            message = "保存成功，变动信息：" + "；".join(changes) if changes else "无变动"
            return JsonResponse({"message": message}, status=200)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Invalid request method."}, status=405)

def moldset_info(request):
    """
    通过 GET 请求的 'code' 参数获取对应 MoldSet 的可用套数和负责人信息
    """
    code = request.GET.get('code')
    try:
        moldset = MoldSet.objects.get(code=code)
        data = {
            "available_sets": moldset.available_sets,
            "person_in_charge": moldset.person_in_charge
        }
        return JsonResponse(data, status=200)
    except MoldSet.DoesNotExist:
        return JsonResponse({"error": "MoldSet not found."}, status=404)
