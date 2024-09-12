from django.db import models
from molds.models import MoldSet
from django.utils import timezone

class Shelf(models.Model):
    code = models.CharField(max_length=3, unique=True, verbose_name="货架格编号")
    max_box_capacity = models.PositiveIntegerField(verbose_name="每格最大箱数")

    def __str__(self):
        return f"Shelf {self.code}"

class Product(models.Model):
    product_number = models.CharField(max_length=100, unique=True, verbose_name="产品编号")
    product_name = models.CharField(max_length=100, verbose_name="产品名称")
    mold_set = models.ForeignKey(MoldSet, on_delete=models.CASCADE, verbose_name="模具套装")
    total_quantity = models.PositiveIntegerField(default=0, verbose_name="总数量")

    # 每箱个数，默认值为100
    items_per_box = models.PositiveIntegerField(default=100, verbose_name="每箱个数")
    
    # 检验标准
    hardness_standard = models.FloatField(null=True, blank=True, verbose_name="硬度标准")
    tooth_resistance_standard = models.FloatField(null=True, blank=True, verbose_name="齿抗标准")
    outer_diameter_standard = models.FloatField(null=True, blank=True, verbose_name="外径标准")
    inner_diameter_standard = models.FloatField(null=True, blank=True, verbose_name="内孔标准")
    yield_rate = models.FloatField(default=100.0, verbose_name="良率")

    def __str__(self):
        return f"{self.product_number} - Total Quantity: {self.total_quantity}"

class ShelfProduct(models.Model):
    shelf = models.ForeignKey(Shelf, on_delete=models.CASCADE, verbose_name="货架")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="产品")
    box_count = models.PositiveIntegerField(verbose_name="箱数")
    inbound_time = models.DateTimeField(default=timezone.now, verbose_name="入库时间")  # 入库时间

    class Meta:
        unique_together = ('shelf', 'product')

    def __str__(self):
        return f"Shelf {self.shelf.code} - Product {self.product.product_number} - Boxes: {self.box_count}"

class InventoryOperation(models.Model):
    OPERATION_CHOICES = [
        ('inbound', '入库'),
        ('outbound', '出库'),
        ('merge', '并库'),
    ]

    id = models.AutoField(primary_key=True)
    operation_type = models.CharField(max_length=10, choices=OPERATION_CHOICES, verbose_name="操作类型")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="产品")
    shelf = models.ForeignKey(Shelf, on_delete=models.CASCADE, verbose_name="货架格")
    quantity = models.PositiveIntegerField(verbose_name="操作箱数")
    details_json = models.JSONField(verbose_name="操作详情", default=dict)
    created_at = models.DateTimeField(default=timezone.now, verbose_name="操作时间")

    def __str__(self):
        return f"{self.operation_type} - {self.product.product_number} on {self.shelf.code} ({self.quantity} boxes)"
