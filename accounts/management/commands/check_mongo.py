from django.core.management.base import BaseCommand
from project.mongo import mongo_ping


class Command(BaseCommand):
    help = 'Verifies live connectivity to MongoDB Atlas configured via MONGODB_URI'

    def handle(self, *args, **options):
        ok, detail = mongo_ping()
        if ok:
            self.stdout.write(self.style.SUCCESS(f"OK: {detail}"))
        else:
            self.stdout.write(self.style.WARNING(f"NOT CONNECTED: {detail}"))
