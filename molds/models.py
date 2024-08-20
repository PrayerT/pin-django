from django.db import models
from django.contrib.auth.models import User
from django.contrib.postgres.fields import ArrayField

# 模具套装模型
class MoldSet(models.Model):

    PERSON_IN_CHARGE_CHOICES = [
        ('黄振荣，施耀辉', '黄振荣，施耀辉'),
        ('周洪健', '周洪健'),
        ('陆李铭', '陆李铭'),
        ('陆水春', '陆水春'),
        ('未定', '未定'),
    ]
    
    name = models.CharField(max_length=100, verbose_name="模具套装名称")
    code = models.CharField(max_length=50, unique=True, verbose_name="模具套装编号")
    location = models.CharField(max_length=100, verbose_name="位置")
    partitions = models.JSONField(default=dict, blank=True, null=True, verbose_name="分区")
    warning_threshold = models.IntegerField(verbose_name="预警下限")
    status = models.CharField(max_length=50, choices=[('enough', '可用'), ('not_enough', '需补充')], verbose_name="状态")
    person_in_charge = models.CharField(max_length=100, choices=PERSON_IN_CHARGE_CHOICES, default="未定", verbose_name="负责人")
    need_refresh = models.BooleanField(default=False, verbose_name="需要刷新")

    def __str__(self):
        return self.name

    @property
    def available_sets(self):
        grouped_modules = {}
        for module in self.modules.all():
            grouped_modules.setdefault(module.location_code, []).append(module)
        
        available_counts = [
            sum(1 for module in modules if module.module_status == 'available')
            for modules in grouped_modules.values()
        ]
        
        if available_counts:
            return min(available_counts)
        return 0
    
    def save(self, *args, **kwargs):
        # 先确保 warning_threshold 是整数类型
        if isinstance(self.warning_threshold, str):
            self.warning_threshold = int(self.warning_threshold)

        # 先保存实例，以确保它有主键
        super().save(*args, **kwargs)

        # 保存后再访问与其相关的字段，如 modules
        if self.available_sets <= self.warning_threshold:
            self.status = 'not_enough'
        else:
            self.status = 'enough'
        
        # 再次保存更新后的 status
        super().save(update_fields=['status'])

class MoldModule(models.Model):
    location_code = models.CharField(max_length=10, verbose_name="位置代号")
    unique_code = models.CharField(max_length=100, unique=True, verbose_name="唯一编号")
    outbound_time = models.DateTimeField(null=True, blank=True, verbose_name="出库时间")
    confirmed_outbound_time = models.DateTimeField(null=True, blank=True, verbose_name="确认出库时间")
    inbound_time = models.DateTimeField(null=True, blank=True, verbose_name="入库时间")
    lender = models.CharField(max_length=100, null=True, blank=True, verbose_name="出借人")
    module_status = models.CharField(max_length=50, choices=[('available', '可用'), ('pending', '待出库'), ('outbound', '已出库'), ('damaged', '损坏')], verbose_name="模块状态")
    mold_set = models.ForeignKey(MoldSet, on_delete=models.CASCADE, related_name='modules', verbose_name="所属模具套装")

    def __str__(self):
        return self.unique_code

# 操作记录模型
class OperationRecord(models.Model):
    operation_time = models.DateTimeField(auto_now_add=True, verbose_name="操作时间")
    operation_type = models.CharField(max_length=50, choices=[('outbound', '出库'), ('inbound', '入库'), ('damage_report', '报损')], verbose_name="操作名")
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="操作员工")
    mold = models.ForeignKey(MoldSet, on_delete=models.CASCADE, verbose_name="操作模具")
    mold_modules = models.ManyToManyField(MoldModule, verbose_name="操作模块")
    lender = models.CharField(max_length=100, null=True, blank=True, verbose_name="出借人")
    status = models.CharField(max_length=50, verbose_name="状态")
    confirmed_outbound_time = models.DateTimeField(null=True, blank=True, verbose_name="确认出库时间")

    def __str__(self):
        return f"{self.operation_type} - {self.mold_module.unique_code}"

