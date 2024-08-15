from django.db import models
from django.contrib.auth.models import User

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
    available_sets = models.IntegerField(verbose_name="可用套数")
    warning_threshold = models.IntegerField(verbose_name="预警下限")
    status = models.CharField(max_length=50, choices=[('enough', '可用'), ('not_enough', '未激活')], verbose_name="状态")
    person_in_charge = models.CharField(max_length=100, choices=PERSON_IN_CHARGE_CHOICES, default="未定", verbose_name="负责人")

    def __str__(self):
        return self.name

# 模具套装模块模型
class MoldModule(models.Model):
    location_code = models.CharField(max_length=10, verbose_name="位置代号")
    unique_code = models.CharField(max_length=100, unique=True, verbose_name="唯一编号")
    outbound_time = models.DateTimeField(null=True, blank=True, verbose_name="出库时间")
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
    mold_module = models.ForeignKey(MoldModule, on_delete=models.CASCADE, verbose_name="操作模块")
    lender = models.CharField(max_length=100, null=True, blank=True, verbose_name="出借人")
    status = models.CharField(max_length=50, verbose_name="状态")
    confirmed_outbound_time = models.DateTimeField(null=True, blank=True, verbose_name="确认出库时间")

    def __str__(self):
        return f"{self.operation_type} - {self.mold_module.unique_code}"

