from datetime import date, timedelta
from django.core.management.base import BaseCommand
from inventory.models import Asset, Employee

class Command(BaseCommand):
    help = "Create a small demo inventory if the database is empty."
    def handle(self, *args, **options):
        if Asset.objects.exists():
            self.stdout.write(self.style.WARNING("Assets already exist; no demo data added.")); return
        people = [
            Employee(name="Aarav Mehta", email="aarav@example.com", designation="Designer", department="Design", location="Mumbai"),
            Employee(name="Mira Shah", email="mira@example.com", designation="Engineer", department="Engineering", location="Mumbai"),
            Employee(name="Kabir Rao", email="kabir@example.com", designation="Analyst", department="Finance", location="Pune"),
        ]
        Employee.objects.bulk_create(people)
        rows = [
            ("MacBook Pro 14", "Laptop", "Apple", "M3 Pro", "AST-DEMO001", "Assigned", "Good", "Mumbai HQ"),
            ("ThinkPad X1", "Laptop", "Lenovo", "Carbon Gen 11", "AST-DEMO002", "Available", "Good", "Mumbai HQ"),
            ("Dell UltraSharp", "Monitor", "Dell", "U2723QE", "AST-DEMO003", "Available", "New", "Pune Office"),
            ("iPhone 15", "Phone", "Apple", "15", "AST-DEMO004", "Damaged", "Damaged", "Mumbai HQ"),
            ("Cisco Switch", "Network", "Cisco", "Catalyst 9200", "AST-DEMO005", "Under Maintenance", "Fair", "Server room"),
        ]
        for name, category, brand, model, serial, status, condition, location in rows:
            Asset.objects.create(name=name, category=category, brand=brand, model=model, serial_number=serial, status=status, condition=condition, location=location, purchase_date=date.today()-timedelta(days=150), warranty_expiry=date.today()+timedelta(days=215))
        self.stdout.write(self.style.SUCCESS("Demo inventory created. Create an administrator with createsuperuser, then sign in."))
