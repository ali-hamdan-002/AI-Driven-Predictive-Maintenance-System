import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from django.db import transaction

from ai.models import Filter, Routine

class Command(BaseCommand):
    help = 'Import telemetry CSV into Routine model, optionally rounding float values.'

    def add_arguments(self, parser):
        parser.add_argument('csv_path', type=str, help='Path to PdM_telemetry.csv')
        parser.add_argument('--batch', type=int, default=1000,
                            help='bulk_create batch size (e.g. 1000)')
        parser.add_argument('--decimals', type=int, default=None,
                            help='Decimal places to round float values (e.g. 4)')

    @transaction.atomic
    def handle(self, *args, **opts):
        path = opts['csv_path']
        batch = opts['batch']
        decimals = opts['decimals']

        def parse_ts(s):
            return datetime.strptime(s, '%Y-%m-%d %H:%M:%S')

        def round_value(val):
            return round(val, decimals) if decimals is not None else val

        instances = []
        total = 0

        with open(path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                total += 1
                machine = int(row['machineID'])
                try:
                    filt = Filter.objects.get(pk=machine)
                except Filter.DoesNotExist:
                    self.stderr.write(f"Skipping unknown Filter ID {machine} at row {total}")
                    continue

                inst = Routine(
                    filter=filt,
                    timestamp=parse_ts(row['datetime']),
                    volt=round_value(float(row['volt'])),
                    rotate=round_value(float(row['rotate'])),
                    pressure=round_value(float(row['pressure'])),
                    vibration=round_value(float(row['vibration'])),
                )
                instances.append(inst)

                if len(instances) >= batch:
                    Routine.objects.bulk_create(instances)
                    self.stdout.write(f"Inserted {len(instances)} rows (total {total})")
                    instances = []

        if instances:
            Routine.objects.bulk_create(instances)
            self.stdout.write(f"Inserted final batch {len(instances)} rows")

        self.stdout.write(self.style.SUCCESS(
            f"Import complete: {total} rows processed."
        ))
