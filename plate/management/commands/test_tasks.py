from django.core.management.base import BaseCommand
from django.db import transaction
import random
from plate.models import Task
from molds.models import MoldSet

class Command(BaseCommand):
    help = "生成或删除测试用的 Task 数据"

    def add_arguments(self, parser):
        parser.add_argument("--action", type=str, required=True,
                            help="可用: seed / clear")
        parser.add_argument("--count", type=int, default=5, help="生成的任务数量")

    @transaction.atomic
    def handle(self, *args, **options):
        action = options["action"]
        if action == "seed":
            count = options["count"]
            self.seed_tasks(count)
        elif action == "clear":
            self.clear_tasks()
        else:
            self.stdout.write("无效操作，请使用 seed 或 clear")

    def seed_tasks(self, count):
        moldsets = MoldSet.objects.all()
        if not moldsets:
            self.stdout.write("当前没有可用的 MoldSet 数据，无法生成测试任务")
            return
        for i in range(count):
            moldset = random.choice(moldsets)
            needed_product_sets = random.choice([1000, 2000, 5000, 10000])
            needed_moldsets = random.randint(1, 10)
            Task.objects.create(
                moldset=moldset,
                needed_product_sets=needed_product_sets,
                needed_moldsets=needed_moldsets,
                board_production=random.choice(["_today", "_tomorrow", "_total", "_urgent"]),
                board_mold=random.choice(["_priority", "_today", "_tomorrow", "_total"])
            )
        self.stdout.write(f"已生成 {count} 条测试任务")

    def clear_tasks(self):
        deleted_count, _ = Task.objects.all().delete()
        self.stdout.write(f"已删除 {deleted_count} 条测试任务")