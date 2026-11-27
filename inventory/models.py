import uuid
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models import Q
from django.utils import timezone

class UserManager(BaseUserManager):
    use_in_migrations = True
    def _create_user(self, email, password, **extra):
        if not email: raise ValueError("An email address is required")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password); user.save(using=self._db); return user
    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False); extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)
    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True); extra.setdefault("is_superuser", True); extra.setdefault("role", "admin")
        return self._create_user(email, password, **extra)

class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    ROLE_CHOICES = [("admin", "Administrator"), ("staff", "Staff member"), ("user", "Standard user")]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="user")
    THEME_CHOICES = [("light", "Light"), ("dark", "Dark"), ("jet", "Jet · Purple"), ("jet-purple", "Jet · Purple"), ("jet-cyan", "Jet · Cyan"), ("jet-rose", "Jet · Rose"), ("jet-emerald", "Jet · Emerald")]
    appearance_theme = models.CharField(max_length=16, choices=THEME_CHOICES, default="light")
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()
    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = "admin"
            self.is_staff = True
        elif self.role == "admin":
            self.is_staff = True
        else:
            self.is_staff = False
        super().save(*args, **kwargs)
    def __str__(self): return self.email

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["name"]
    def __str__(self): return self.name

class Employee(models.Model):
    employee_id = models.CharField(max_length=24, unique=True, blank=True)
    name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    contact_number = models.CharField(max_length=30, blank=True)
    designation = models.CharField(max_length=100, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="employees")
    location = models.CharField(max_length=100, blank=True)
    employment_status = models.CharField(max_length=20, choices=[("active","Active"),("inactive","Inactive")], default="active")
    created_at = models.DateTimeField(auto_now_add=True)
    def save(self, *args, **kwargs):
        if not self.employee_id: self.employee_id = "EMP-" + uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)
    def __str__(self): return f"{self.name} ({self.employee_id})"

class Asset(models.Model):
    CATEGORIES = [(x,x) for x in ["Computer", "Desktop", "Laptop", "Monitor", "Phone", "Furniture", "Network", "Other"]]
    CONDITIONS = [(x,x) for x in ["New", "Good", "Fair", "Damaged"]]
    STATUSES = [(x,x) for x in ["Available", "Assigned", "Damaged", "Under Maintenance", "Retired"]]
    asset_id = models.CharField(max_length=24, unique=True, blank=True)
    name = models.CharField(max_length=150, verbose_name="Device Name")
    category = models.CharField(max_length=40, choices=CATEGORIES)
    brand = models.CharField(max_length=80, blank=True)
    model = models.CharField(max_length=100, blank=True)
    serial_number = models.CharField(max_length=100, blank=True, db_index=True)
    service_tag = models.CharField(max_length=100, blank=True, verbose_name="Service Tag")
    processor = models.CharField(max_length=150, blank=True, verbose_name="Processor")
    ram = models.CharField(max_length=80, blank=True, verbose_name="RAM")
    operating_system = models.CharField(max_length=120, blank=True, verbose_name="Operating System")
    installed_software = models.TextField(blank=True, verbose_name="Installed Software")
    purchase_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    vendor = models.CharField(max_length=120, blank=True)
    invoice_number = models.CharField(max_length=80, blank=True)
    invoice_file = models.FileField(upload_to="invoices/", blank=True)
    warranty_expiry = models.DateField(null=True, blank=True)
    condition = models.CharField(max_length=20, choices=CONDITIONS, default="Good")
    status = models.CharField(max_length=24, choices=STATUSES, default="Available", db_index=True)
    location = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="assets/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def save(self, *args, **kwargs):
        if not self.asset_id: self.asset_id = "AST-" + uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)
    def __str__(self): return f"{self.asset_id} · {self.name}"

class Assignment(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="assignments")
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="assignments")
    assigned_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    assigned_at = models.DateField(default=timezone.localdate)
    returned_at = models.DateField(null=True, blank=True)
    handover_remarks = models.TextField(blank=True)
    return_remarks = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    class Meta:
        ordering = ["-assigned_at"]
        constraints = [models.UniqueConstraint(fields=["asset"], condition=Q(is_active=True), name="unique_active_asset_assignment")]
    def __str__(self): return f"{self.asset} → {self.employee}"

class Verification(models.Model):
    STATUS = [("pending","Pending"),("verified","Verified"),("not_found","Not Found"),("damaged","Damaged"),("location_mismatch","Location Mismatch")]
    title = models.CharField(max_length=150)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.PROTECT, related_name="verifications")
    verification_date = models.DateField(default=timezone.localdate)
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.title

class VerificationItem(models.Model):
    verification = models.ForeignKey(Verification, on_delete=models.CASCADE, related_name="items")
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT)
    status = models.CharField(max_length=24, choices=Verification.STATUS, default="pending")
    checked_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    class Meta: unique_together = [("verification", "asset")]

class Maintenance(models.Model):
    STATUS = [("open","Open"),("in_progress","In progress"),("completed","Completed")]
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="maintenance_records")
    title = models.CharField(max_length=150)
    service_date = models.DateField(default=timezone.localdate)
    completed_date = models.DateField(null=True, blank=True)
    vendor = models.CharField(max_length=120, blank=True)
    repair_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="open")
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.asset} · {self.title}"

class Activity(models.Model):
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=100)
    details = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]

class CompanySettings(models.Model):
    name = models.CharField(max_length=150, default="Office Assets")
    logo = models.ImageField(upload_to="company/", blank=True)
    class Meta: verbose_name_plural = "Company settings"
    def __str__(self): return self.name
