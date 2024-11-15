from django.db import models

# Create your models here.

class MinioFileIndex(models.Model):
    file_name = models.CharField(max_length=255, unique=True)  # 文件名作为唯一标识
    file_size = models.BigIntegerField()  # 文件大小
    last_modified = models.DateTimeField()  # 文件的最后修改时间

    def __str__(self):
        return self.file_name