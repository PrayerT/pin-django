from django.db import models
from molds.models import *
from django.utils import timezone

class Check(models.Model):
    code = models.ForeignKey(MoldSet, on_delete=models.CASCADE, related_name='checks', verbose_name="模具套装编号")
    date = models.DateField(default=timezone.now, verbose_name="检查日期")
    actual_hardness = models.JSONField(default=list, blank=True, null=True, verbose_name="实际硬度")
    actual_tooth_resistance = models.JSONField(default=list, blank=True, null=True, verbose_name="实际齿抗")
    outer_diameter = models.JSONField(default=list, blank=True, null=True, verbose_name="外径")
    inner_diameter = models.JSONField(default=list, blank=True, null=True, verbose_name="内孔")
    remarks = models.TextField(blank=True, null=True, verbose_name="备注")
    qualified = models.BooleanField(default=False, verbose_name="是否合格")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        # 更新良率
        total_checks = len(self.actual_hardness)
        if total_checks > 0:
            passing_checks = sum(
                1 for i in range(total_checks)
                if (self.code.hardness_standard - 1 <= self.actual_hardness[i] <= self.code.hardness_standard + 1) and
                   (self.code.tooth_resistance_standard - 1 <= self.actual_tooth_resistance[i] <= self.code.tooth_resistance_standard + 1) and
                   (self.code.outer_diameter_standard - 1 <= self.outer_diameter[i] <= self.code.outer_diameter_standard + 1) and
                   (self.code.inner_diameter_standard - 1 <= self.inner_diameter[i] <= self.code.inner_diameter_standard + 1)
            )
            self.code.yield_rate = (passing_checks / total_checks) * 100
            self.code.save(update_fields=['yield_rate'])

    def __str__(self):
        return f"Check {self.code} on {self.date}"
