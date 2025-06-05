from django.db import models
from django.contrib.auth.models import User

# 模具套装模型
class MoldSet(models.Model):

    PERSON_IN_CHARGE_CHOICES = [
        ('黄振荣，施耀辉', '黄振荣'),
        ('周洪健', '周洪健'),
        ('陆李铭', '陆李铭'),
        ('陆水春', '施耀辉'),
        ('顾春辉', '顾春辉'),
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

    # 模具套装的标准参数
    hardness_standard = models.FloatField(null=True, blank=True, verbose_name="硬度标准")
    tooth_resistance_standard = models.FloatField(null=True, blank=True, verbose_name="齿抗标准")
    outer_diameter_standard = models.FloatField(null=True, blank=True, verbose_name="外径标准")
    inner_diameter_standard = models.FloatField(null=True, blank=True, verbose_name="内孔标准")
    yield_rate = models.FloatField(default=100.0, verbose_name="良率")

    def __str__(self):
        return self.name

    @property
    def available_sets(self):
        # 初始化所有预期的 location_code，初始值为 0
        available_modules = self._initialize_available_modules()
        
        # 统计每个 location_code 中可用的模块数，排除损坏的模块
        for module in self.modules.exclude(module_status='damaged'):
            location_code = module.location_code
            if location_code in available_modules:
                available_modules[location_code] += 1
        
        # 获取所有分区的可用模块数
        available_counts = list(available_modules.values())
        
        # 返回最小的可用模块数，作为可用套数
        if available_counts:
            return min(available_counts)
        return 0

    def _initialize_available_modules(self):
        # 初始化字典，包含所有可能的 location_code，初始值为 0
        available_modules = {}
        
        for key, value in self.partitions.items():
            for i in range(1, value + 1):
                # 生成完整的 location_code
                location_code = f"{key}{chr(64+i)}"
                available_modules[location_code] = 0
        
        return available_modules
    
    @property
    def missing_partitions(self):
        # 初始化字典，所有位置初始值为 0
        available_modules = self._initialize_available_modules()
        
        print(f"Initial available_modules: {available_modules}")

        # 统计每个分区的可用模块数，排除损坏的模块
        for module in self.modules.exclude(module_status='damaged'):
            location_code = module.location_code
            if location_code in available_modules:
                available_modules[location_code] += 1

        print(f"Grouped modules by location_code after counting: {available_modules}")

        # 查找低于预警套数的 location_code
        missing = [
            location_code for location_code, count in available_modules.items()
            if count < self.warning_threshold
        ]

        print(f"Missing partitions (location_codes) with count below threshold ({self.warning_threshold}): {missing}")
        
        result = ', '.join(missing) if missing else '无缺失'
        print(f"Resulting missing_partitions: {result}\n")
        return result
    
    def save(self, *args, **kwargs):
        # 先确保 warning_threshold 是整数类型
        if isinstance(self.warning_threshold, str):
            self.warning_threshold = int(self.warning_threshold)

        # 先保存实例，以确保它有主键
        super().save(*args, **kwargs)

        # 保存后再访问与其相关的字段，如 modules
        if self.available_sets < self.warning_threshold:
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
    module_status = models.CharField(
        max_length=50,
        choices=[
            ('available', '可用'),
            ('pending', '待出库'),
            ('outbound', '已出库'),
            ('damaged', '损坏'),
            ('to_be_tested', '待检测')  # 新增状态
        ],
        verbose_name="模块状态"
    )
    mold_set = models.ForeignKey(MoldSet, on_delete=models.CASCADE, related_name='modules', verbose_name="所属模具套装")
    press_counts = models.JSONField(default=list, verbose_name="压制数量")

    def __str__(self):
        return self.unique_code

# 操作记录模型
class OperationRecord(models.Model):
    operation_time = models.DateTimeField(auto_now_add=True, verbose_name="操作时间")
    operation_type = models.CharField(max_length=50, choices=[('outbound', '出库'), ('inbound', '入库'), ('damage_report', '报损'), ('repair_inbound', '修补入库')], verbose_name="操作名")
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="操作员工")
    mold = models.ForeignKey(MoldSet, on_delete=models.CASCADE, verbose_name="操作模具")
    mold_modules = models.ManyToManyField(MoldModule, verbose_name="操作模块")
    lender = models.CharField(max_length=100, null=True, blank=True, verbose_name="出借人")
    status = models.CharField(max_length=50, verbose_name="状态")
    confirmed_outbound_time = models.DateTimeField(null=True, blank=True, verbose_name="确认出库时间")

    def __str__(self):
        return f"{self.operation_type} - {self.mold_module.unique_code}"

class ScrapRecord(models.Model):
    unique_code = models.CharField(max_length=100, verbose_name="唯一编号")
    press_counts = models.JSONField(default=list, verbose_name="压制数量")
    scrap_date = models.DateTimeField(auto_now_add=True, verbose_name="报废日期")

    @property
    def total_press_count(self):
        return sum(self.press_counts) if self.press_counts else 0

    def __str__(self):
        return f"{self.unique_code} - {self.scrap_date}"
