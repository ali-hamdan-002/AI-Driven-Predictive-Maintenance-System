import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from django.db import transaction
from ai.models import Filter, Failure

class Command(BaseCommand):
    help = 'Import PdM_failures.csv into Failure model'

    def add_arguments(self, parser):
        parser.add_argument('csv_path', type=str, help='Path to PdM_failures.csv')
        parser.add_argument('--batch', type=int, default=500, help='Batch insert size')

    @transaction.atomic
    def handle(self, *args, **opts):
        def parse_ts(s): return datetime.strptime(s, '%Y-%m-%d %H:%M:%S')
        failure_map = {
            'comp1': Failure.ComponentType.comp1,  # pre_filter
            'comp2': Failure.ComponentType.comp2,  # membrane
            'comp3': Failure.ComponentType.comp3,  # carbon
            'comp4': Failure.ComponentType.comp4,  # uv_bulb
        }
        instances = []
        with open(opts['csv_path'], newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    filt = Filter.objects.get(pk=int(row['machineID']))
                except Filter.DoesNotExist:
                    self.stderr.write(f"Skipping unknown filter ID {row['machineID']}")
                    continue
                
                failure_code = row['failure'].strip()
                if failure_code not in failure_map:
                    self.stderr.write(f"Skipping unknown failure code {failure_code}")
                    continue
                
                inst = Failure(
                    filter=filt,
                    timestamp=parse_ts(row['datetime']),
                    component_type=failure_map[failure_code]
                )
                instances.append(inst)
                if len(instances) >= opts['batch']:
                    Failure.objects.bulk_create(instances); instances = []
        if instances:
            Failure.objects.bulk_create(instances)
        self.stdout.write(self.style.SUCCESS('Imported Failures'))
