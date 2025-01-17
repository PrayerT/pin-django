from django.db import models
from molds.models import MoldSet

class Task(models.Model):
    # 与模具套装建立外键关联，删除任务时级联删除
    moldset = models.ForeignKey(
        MoldSet,
        on_delete=models.CASCADE,
        related_name="tasks",
        verbose_name="关联模具套装",
        default=1
    )
    needed_product_sets = models.IntegerField(default=0, verbose_name="产品数量")
    needed_moldsets = models.IntegerField(default=0, verbose_name="模具数量")
    board_production = models.CharField(max_length=50, default='_total', verbose_name="生产看板标识")
    board_mold = models.CharField(max_length=50, default='_priority', verbose_name="模具看板标识")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    @property
    def code(self):
        # 直接返回关联模具套装的编号
        return self.moldset.code

    @property
    def available_sets(self):
        # 通过关联的 MoldSet 获取可用套数
        return self.moldset.available_sets

    @property
    def person_in_charge(self):
        # 通过关联的 MoldSet 获取负责人信息
        return self.moldset.person_in_charge

    def __str__(self):
        # 显示的字符串中使用关联的 moldset.code
        return f"{self.moldset.code} ({self.product_sets}) on {self.board_mold}"

class TaskChangeLog(models.Model):
    code = models.CharField(max_length=50, verbose_name="厂号")
    old_qty = models.IntegerField(default=0, verbose_name="原数量")
    new_qty = models.IntegerField(default=0, verbose_name="新数量")
    changed_at = models.DateTimeField(auto_now_add=True, verbose_name="变更时间")

    def __str__(self):
        return f"{self.code}: {self.old_qty} -> {self.new_qty} at {self.changed_at}"