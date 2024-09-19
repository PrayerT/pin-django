import os
import django
import sys

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pp.settings')
django.setup()

from molds.models import MoldSet, MoldModule

def get_mold_set_details(mold_set_code, log_file_path):
    try:
        # 打开日志文件以写入模式
        with open(log_file_path, 'w', encoding='utf-8') as log_file:
            # 查询MoldSet
            mold_set = MoldSet.objects.get(code=mold_set_code)
            
            # 写入MoldSet的基本信息
            log_file.write(f"模具套装名称: {mold_set.name}\n")
            log_file.write(f"模具套装编号: {mold_set.code}\n")
            log_file.write(f"位置: {mold_set.location}\n")
            log_file.write(f"预警下限: {mold_set.warning_threshold}\n")
            log_file.write(f"负责人: {mold_set.person_in_charge}\n")
            log_file.write(f"状态: {mold_set.status}\n")
            
            # 写入MoldSet的标准参数
            log_file.write(f"硬度标准: {mold_set.hardness_standard}\n")
            log_file.write(f"齿抗标准: {mold_set.tooth_resistance_standard}\n")
            log_file.write(f"外径标准: {mold_set.outer_diameter_standard}\n")
            log_file.write(f"内径标准: {mold_set.inner_diameter_standard}\n")
            log_file.write(f"良率: {mold_set.yield_rate}\n")
            
            # 写入 Available Sets
            log_file.write(f"可用套数: {mold_set.available_sets}\n")
            
            # 计算并写入 Missing Partitions
            log_file.write(f"缺失的分区: {mold_set.missing_partitions}\n")
            
            # 查询并写入该MoldSet的所有MoldModule的详细信息
            log_file.write("\n模块详细信息:\n")
            for module in MoldModule.objects.filter(mold_set=mold_set):
                log_file.write(f"模块唯一编号: {module.unique_code}\n")
                log_file.write(f"模块位置代号: {module.location_code}\n")
                log_file.write(f"出库时间: {module.outbound_time}\n")
                log_file.write(f"确认出库时间: {module.confirmed_outbound_time}\n")
                log_file.write(f"入库时间: {module.inbound_time}\n")
                log_file.write(f"出借人: {module.lender}\n")
                log_file.write(f"模块状态: {module.module_status}\n")
                log_file.write(f"压制数量: {module.press_counts}\n")
                log_file.write("-" * 30 + "\n")
                
    except MoldSet.DoesNotExist:
        with open(log_file_path, 'w', encoding='utf-8') as log_file:
            log_file.write(f"模具套装编号 {mold_set_code} 不存在\n")
        
if __name__ == '__main__':
    mold_set_code = "Q42452"  # 你想要查询的模具套装编号
    log_file_path = "log.txt"  # 输出的日志文件路径
    get_mold_set_details(mold_set_code, log_file_path)