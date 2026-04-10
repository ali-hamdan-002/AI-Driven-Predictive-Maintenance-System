import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from django.db import transaction
from ai.models import Filter, Maintenance

class Command(BaseCommand):
    help = 'Import PdM_maint.csv into Maintenance model'

    def add_arguments(self, parser):
        parser.add_argument('csv_path', type=str, help='Path to PdM_maint.csv')
        parser.add_argument('--batch', type=int, default=500, help='Batch insert size')

    @transaction.atomic
    def handle(self, *args, **opts):
        def parse_ts(s): return datetime.strptime(s, '%Y-%m-%d %H:%M:%S')
        component_map = {
            'comp1': Maintenance.ComponentType.comp1,  # pre_filter
            'comp2': Maintenance.ComponentType.comp2,  # membrane
            'comp3': Maintenance.ComponentType.comp3,  # carbon
            'comp4': Maintenance.ComponentType.comp4,  # uv_bulb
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
                
                component_code = row['comp'].strip()
                if component_code not in component_map:
                    self.stderr.write(f"Skipping unknown component code {component_code}")
                    continue
                
                inst = Maintenance(
                    filter=filt,
                    timestamp=parse_ts(row['datetime']),
                    component_type=component_map[component_code]
                )
                instances.append(inst)
                if len(instances) >= opts['batch']:
                    Maintenance.objects.bulk_create(instances); instances = []
        if instances:
            Maintenance.objects.bulk_create(instances)
        self.stdout.write(self.style.SUCCESS('Imported Maintenance entries'))
