import random
from molds.models import MoldSet

def add_partitions_to_existing_moldsets():
    moldsets = MoldSet.objects.all()

    for moldset in moldsets:
        partitions = {
            'A': random.randint(1, 5),  # 上冲，数量随机，但不为0
            'B': random.randint(1, 5),  # 中模，数量随机，但不为0
            'C': random.randint(1, 5),  # 下冲，数量随机，但不为0
            'D': random.randint(0, 5),  # 芯棒，数量可为0
            'E': random.randint(0, 5),  # 整形，数量可为0
        }
        
        moldset.partitions = partitions
        moldset.save()

# 执行脚本
add_partitions_to_existing_moldsets()
