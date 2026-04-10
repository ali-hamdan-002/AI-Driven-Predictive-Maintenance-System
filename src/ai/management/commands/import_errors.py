import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from django.db import transaction
from ai.models import Filter, Error

class Command(BaseCommand):
    help = 'Import PdM_errors.csv into Error model'

    def add_arguments(self, parser):
        parser.add_argument('csv_path', type=str, help='Path to PdM_errors.csv')
        parser.add_argument('--batch', type=int, default=500, help='Batch insert size')

    @transaction.atomic
    def handle(self, *args, **opts):
        def parse_ts(s): return datetime.strptime(s, '%Y-%m-%d %H:%M:%S')
        error_map = {
            'error1': Error.ErrorType.error1,  # clogging
            'error2': Error.ErrorType.error2,  # pressure drop
            'error3': Error.ErrorType.error3,  # seal leak
            'error4': Error.ErrorType.error4,  # sensor_fault
            'error5': Error.ErrorType.error5,  # error5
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
                
                error_code = row['errorID'].strip()
                if error_code not in error_map:
                    self.stderr.write(f"Skipping unknown error code {error_code}")
                    continue
                
                inst = Error(
                    filter=filt,
                    timestamp=parse_ts(row['datetime']),
                    type=error_map[error_code]
                )
                instances.append(inst)
                if len(instances) >= opts['batch']:
                    Error.objects.bulk_create(instances); instances = []
        if instances:
            Error.objects.bulk_create(instances)
        self.stdout.write(self.style.SUCCESS('Imported Errors'))
