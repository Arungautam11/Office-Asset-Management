from datetime import date, timedelta
from django.core.management.base import BaseCommand
from inventory.models import Asset, Department, Employee

class Command(BaseCommand):
    help = "Create a small demo inventory if the database is empty."
    def handle(self, *args, **options):
        if Asset.objects.exists():
            self.stdout.write(self.style.WARNING("Assets already exist; no demo data added.")); return
        people = [
            ("Aarav Mehta", "aarav@example.com", "Designer", "Design", "Mumbai"),
            ("Mira Shah", "mira@example.com", "Engineer", "Engineering", "Mumbai"),
            ("Kabir Rao", "kabir@example.com", "Analyst", "Finance", "Pune"),
        ]
        for name, email, designation, department_name, location in people:
            department, _ = Department.objects.get_or_create(name=department_name)
            Employee.objects.create(name=name, email=email, designation=designation, department=department, location=location)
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
