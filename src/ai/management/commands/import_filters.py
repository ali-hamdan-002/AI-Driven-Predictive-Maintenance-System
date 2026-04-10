import csv
from django.core.management.base import BaseCommand
from django.db import transaction

from ai.models import Filter

class Command(BaseCommand):
    help = 'Import Filter records from PdM_machines.csv'

    def add_arguments(self, parser):
        parser.add_argument('csv_path', type=str, help='Path to PdM_machines.csv')
        parser.add_argument('--batch', type=int, default=500, help='Batch size')

    @transaction.atomic
    def handle(self, *args, **options):
        path = options['csv_path']
        batch = options['batch']
        to_create = []

        with open(path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                to_create.append(Filter(
                    id=int(row['machineID']),
                    model=row['model'],
                    age=int(row['age'])
                ))
                if len(to_create) >= batch:
                    Filter.objects.bulk_create(to_create)
                    to_create = []

        if to_create:
            Filter.objects.bulk_create(to_create)

        self.stdout.write(self.style.SUCCESS('Successfully imported filter records.'))
