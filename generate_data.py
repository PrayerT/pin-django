import random
from molds.models import MoldSet  # 确保替换myapp为你的Django应用名称

def generate_sample_data():
    person_in_charge_choices = [
        '黄振荣，施耀辉',
        '周洪健',
        '陆李铭',
        '陆水春',
        '未定'
    ]
    
    sample_data = []
    
    for i in range(15):  # 生成15条数据
        name = f"样例{i+1}"
        code = f"Q{i+1111}"  # 简单生成唯一编号
        location = f"j{random.randint(1, 20)}"
        
        # 生成可用套数和预警下限
        available_sets = random.randint(1, 10)
        warning_threshold = random.randint(1, available_sets)  # 确保warning_threshold <= available_sets
        
        # 根据available_sets和warning_threshold决定status
        if available_sets <= warning_threshold:
            status = 'not_enough'
        else:
            status = 'enough'
        
        person_in_charge = random.choice(person_in_charge_choices)
        
        sample_data.append(MoldSet(
            name=name,
            code=code,
            location=location,
            available_sets=available_sets,
            warning_threshold=warning_threshold,
            status=status,
            person_in_charge=person_in_charge
        ))
    
    # 批量创建数据
    MoldSet.objects.bulk_create(sample_data)

# 执行脚本
generate_sample_data()
