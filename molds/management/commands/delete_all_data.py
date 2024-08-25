from django.core.management.base import BaseCommand
from molds.models import MoldSet, MoldModule, OperationRecord

class Command(BaseCommand):
    help = 'Deletes all MoldSet, MoldModule, and OperationRecord instances from the database.'

    def handle(self, *args, **kwargs):
        # 删除 OperationRecord 实例并输出信息
        operation_records = OperationRecord.objects.all()
        for record in operation_records:
            self.stdout.write(f"删除时间为 {record.operation_time.strftime('%Y-%m-%d %H:%M:%S')} 的记录")
            record.delete()

        # 删除 MoldModule 实例并输出信息
        mold_modules = MoldModule.objects.all()
        for module in mold_modules:
            self.stdout.write(f"删除唯一编号为 {module.unique_code} 的模组")
            module.delete()

        # 删除 MoldSet 实例并输出信息
        mold_sets = MoldSet.objects.all()
        for mold_set in mold_sets:
            self.stdout.write(f"删除厂号为 {mold_set.code} 的模具")
            mold_set.delete()

        self.stdout.write(self.style.SUCCESS('所有数据已成功删除。'))
