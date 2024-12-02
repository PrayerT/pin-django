from django.core.management.base import BaseCommand
from molds.models import MoldModule

class Command(BaseCommand):
    help = 'Update all unique_code fields in MoldModule to ensure consistent numbering.'

    def handle(self, *args, **kwargs):
        modules = MoldModule.objects.all()

        for module in modules:
            # 解析现有的 unique_code
            parts = module.unique_code.split('-')
            if len(parts) < 3:
                self.stdout.write(self.style.WARNING(f"Skipping invalid unique_code: {module.unique_code}"))
                continue
            
            try:
                # 尝试解析数字部分
                number = int(parts[2])
                formatted_number = f"{number:02}"  # 补零到两位
                new_unique_code = f"{parts[0]}-{parts[1]}-{formatted_number}"
                
                # 更新 unique_code
                if module.unique_code != new_unique_code:
                    self.stdout.write(f"Updating {module.unique_code} → {new_unique_code}")
                    module.unique_code = new_unique_code
                    module.save()
            except ValueError:
                self.stdout.write(self.style.ERROR(f"Error parsing number in unique_code: {module.unique_code}"))
                continue

        self.stdout.write(self.style.SUCCESS("All unique_code fields updated successfully!"))
