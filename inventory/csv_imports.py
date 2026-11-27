"""CSV import helpers for asset and employee records."""
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from io import StringIO

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from .models import Asset, Department, Employee


MAX_IMPORT_ROWS = 5000


def _read_rows(upload):
    if upload.size > 10 * 1024 * 1024:
        raise ValueError("CSV files must be 10 MB or smaller.")
    try:
        stream = StringIO(upload.read().decode("utf-8-sig"), newline="")
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError("The CSV file is empty or has no header row.")
        headers = [header.strip() if header else "" for header in reader.fieldnames]
        if len(headers) != len(set(headers)):
            raise ValueError("The CSV contains duplicate column names.")
        reader.fieldnames = headers
        return reader
    except UnicodeDecodeError as exc:
        raise ValueError("The file must use UTF-8 encoding.") from exc


def _clean(row):
    return {key: (value or "").strip() for key, value in row.items() if key is not None}


def _validate_headers(reader, allowed, required):
    headers = set(reader.fieldnames)
    unknown = headers - allowed
    missing = required - headers
    if unknown:
        raise ValueError("Unknown columns: " + ", ".join(sorted(unknown)))
    if missing:
        raise ValueError("Required columns missing: " + ", ".join(sorted(missing)))


def _date_value(value, label, errors):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        errors.append(f"{label} must use YYYY-MM-DD format.")
        return None


def _model_errors(instance):
    try:
        instance.full_clean()
    except ValidationError as exc:
        if hasattr(exc, "message_dict"):
            return [f"{field}: {', '.join(messages)}" for field, messages in exc.message_dict.items()]
        return exc.messages
    return []


def import_assets(upload):
    reader = _read_rows(upload)
    allowed = {"asset_id", "name", "category", "brand", "model", "serial_number", "service_tag", "processor", "ram", "operating_system", "installed_software", "purchase_date", "purchase_cost", "vendor", "invoice_number", "warranty_expiry", "condition", "status", "location", "description"}
    _validate_headers(reader, allowed, {"name", "category"})
    records, errors = [], []
    for line, raw in enumerate(reader, start=2):
        if line > MAX_IMPORT_ROWS + 1:
            errors.append(f"Only {MAX_IMPORT_ROWS} data rows are allowed per file.")
            break
        row = _clean(raw)
        if not any(row.values()):
            continue
        values = {key: value for key, value in row.items() if key in allowed and value != ""}
        for key in ("purchase_date", "warranty_expiry"):
            if key in values:
                parsed = _date_value(values[key], key, row_errors := [])
                errors.extend(f"Row {line}: {error}" for error in row_errors)
                if parsed:
                    values[key] = parsed
                else:
                    values.pop(key, None)
        if "purchase_cost" in values:
            try:
                values["purchase_cost"] = Decimal(values["purchase_cost"])
            except InvalidOperation:
                errors.append(f"Row {line}: purchase_cost must be a valid number.")
                values.pop("purchase_cost", None)
        record = Asset(**values)
        row_errors = _model_errors(record)
        errors.extend(f"Row {line}: {error}" for error in row_errors)
        records.append(record)
    if not records:
        errors.append("The CSV contains no data rows.")
    if errors:
        return 0, errors
    try:
        with transaction.atomic():
            for record in records:
                record.save()
    except IntegrityError:
        return 0, ["Import was not saved because an asset ID conflicts with an existing record or another row in this file."]
    return len(records), []


def import_employees(upload):
    reader = _read_rows(upload)
    allowed = {"employee_id", "name", "email", "contact_number", "designation", "department", "location", "employment_status"}
    _validate_headers(reader, allowed, {"name", "email", "department"})
    departments = {department.name.casefold(): department for department in Department.objects.all()}
    records, errors = [], []
    for line, raw in enumerate(reader, start=2):
        if line > MAX_IMPORT_ROWS + 1:
            errors.append(f"Only {MAX_IMPORT_ROWS} data rows are allowed per file.")
            break
        row = _clean(raw)
        if not any(row.values()):
            continue
        department_name = row.get("department", "")
        department = departments.get(department_name.casefold())
        if not department:
            errors.append(f"Row {line}: department '{department_name}' does not exist. Add it under Departments first.")
            continue
        values = {key: value for key, value in row.items() if key in allowed and key != "department" and value != ""}
        if "employment_status" in values:
            values["employment_status"] = values["employment_status"].casefold()
        record = Employee(department=department, **values)
        row_errors = _model_errors(record)
        errors.extend(f"Row {line}: {error}" for error in row_errors)
        records.append(record)
    if not records:
        errors.append("The CSV contains no data rows.")
    if errors:
        return 0, errors
    try:
        with transaction.atomic():
            for record in records:
                record.save()
    except IntegrityError:
        return 0, ["Import was not saved because an employee ID or email conflicts with an existing record or another row in this file."]
    return len(records), []
