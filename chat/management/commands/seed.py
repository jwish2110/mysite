import random
from datetime import timedelta
from decimal import Decimal

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import models
from django.utils import timezone


DAYS_BACK = 30
READINGS_PER_DAY = 4


def get_pages_model(name):
    try:
        return apps.get_model("pages", name)
    except LookupError as exc:
        raise CommandError(
            f"找不到 pages.{name}。請先確認 pages app 存在，且已加入 INSTALLED_APPS。"
        ) from exc


def concrete_fields(model):
    return [
        field
        for field in model._meta.fields
        if not field.primary_key and not isinstance(field, (models.AutoField, models.BigAutoField))
    ]


def find_fk_field(model, target_model):
    for field in model._meta.fields:
        if isinstance(field, models.ForeignKey) and field.remote_field.model == target_model:
            return field.name
    return None


def field_has_default(field):
    return field.default is not models.NOT_PROVIDED or getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False)


def is_required(field):
    return not field.blank and not field.null and not field_has_default(field)


def value_for_field(field, seed_index=1, status="normal", measured_at=None):
    name = field.name.lower()
    internal_type = field.get_internal_type()

    if getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False):
        return None

    if isinstance(field, models.DateTimeField):
        return measured_at or timezone.now()
    if isinstance(field, models.DateField):
        return (measured_at or timezone.now()).date()
    if isinstance(field, models.BooleanField):
        return False

    if "status" in name:
        return status
    if "code" in name:
        return str(seed_index)
    if "name" in name or "title" in name:
        return f"{seed_index} 號池"
    if "farm" in name:
        return "示範養殖場"
    if "location" in name or "address" in name:
        return "雲林縣虎尾鎮"
    if "species" in name:
        return "虱目魚"
    if "alert" in name:
        return "溶氧偏低，請留意增氧設備。" if status == "danger" else ""
    if "description" in name or "note" in name or "message" in name:
        return "AI 助理示範資料"

    if "ph" == name or name.endswith("_ph") or "ph_" in name:
        value = 7.8
    elif "oxygen" in name or name in {"do", "dissolved_oxygen"}:
        value = 3.2 if status == "danger" else 6.4
    elif "salinity" in name:
        value = 25.0
    elif "humidity" in name:
        value = 68.0
    elif "illuminance" in name or "lux" in name or "light" in name:
        value = 820.0
    elif "temperature" in name or "temp" in name:
        value = 28.0
    elif "water" in name and "quality" in name:
        value = 82.0
    else:
        value = seed_index

    if internal_type in {"IntegerField", "PositiveIntegerField", "SmallIntegerField", "PositiveSmallIntegerField"}:
        return int(value)
    if internal_type == "DecimalField":
        return Decimal(str(value))
    if internal_type == "FloatField":
        return float(value)
    if internal_type in {"CharField", "TextField", "SlugField"}:
        return str(value)
    return value


def build_kwargs(model, seed_index=1, status="normal", measured_at=None, relations=None):
    relations = relations or {}
    kwargs = {}
    for field in concrete_fields(model):
        if isinstance(field, models.ForeignKey):
            related = relations.get(field.remote_field.model)
            if related is not None:
                kwargs[field.name] = related
            elif is_required(field):
                raise CommandError(f"{model.__name__}.{field.name} 是必填 ForeignKey，但 seed 無法建立關聯。")
            continue

        value = value_for_field(field, seed_index=seed_index, status=status, measured_at=measured_at)
        if value is None and not is_required(field):
            continue
        kwargs[field.name] = value
    return kwargs


def create_farm(Farm):
    name_field = "name" if any(field.name == "name" for field in Farm._meta.fields) else None
    defaults = build_kwargs(Farm, seed_index=1)
    if name_field:
        defaults.pop(name_field, None)
        farm, _ = Farm.objects.get_or_create(**{name_field: "示範養殖場"}, defaults=defaults)
        return farm
    return Farm.objects.create(**defaults)


def create_pond(Pond, Farm, farm, index):
    defaults = build_kwargs(Pond, seed_index=index, relations={Farm: farm})
    unique_lookup = {}
    field_names = {field.name for field in Pond._meta.fields}
    if "code" in field_names:
        unique_lookup["code"] = str(index)
        defaults.pop("code", None)
    elif "name" in field_names:
        unique_lookup["name"] = f"{index} 號池"
        defaults.pop("name", None)

    if unique_lookup:
        pond, _ = Pond.objects.get_or_create(**unique_lookup, defaults=defaults)
        return pond
    return Pond.objects.create(**defaults)


class Command(BaseCommand):
    help = "Seed demo Farm/Pond/PondReading/SensorReading data for the chatbot."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing demo data first.")

    def handle(self, *args, **options):
        Farm = get_pages_model("Farm")
        Pond = get_pages_model("Pond")
        PondReading = get_pages_model("PondReading")
        SensorReading = get_pages_model("SensorReading")

        if options["reset"]:
            PondReading.objects.all().delete()
            SensorReading.objects.all().delete()
            Pond.objects.all().delete()
            Farm.objects.all().delete()
            self.stdout.write(self.style.WARNING("Cleared existing pages demo data."))

        farm = create_farm(Farm)
        ponds = [create_pond(Pond, Farm, farm, index) for index in range(1, 4)]

        now = timezone.now().replace(minute=0, second=0, microsecond=0)
        rng = random.Random(42)
        pond_readings_created = 0

        for pond_index, pond in enumerate(ponds, start=1):
            for day_offset in range(DAYS_BACK):
                day = now - timedelta(days=day_offset)
                for slot in range(READINGS_PER_DAY):
                    measured_at = day.replace(hour=6 + slot * 5)
                    danger = pond_index == 1 and day_offset < 2
                    kwargs = build_kwargs(
                        PondReading,
                        seed_index=pond_index,
                        status="danger" if danger else "normal",
                        measured_at=measured_at,
                        relations={Pond: pond},
                    )

                    for key in list(kwargs):
                        lower_key = key.lower()
                        if "oxygen" in lower_key or lower_key in {"do", "dissolved_oxygen"}:
                            kwargs[key] = round(rng.uniform(2.5, 3.8), 1) if danger else round(rng.uniform(5.5, 7.5), 1)
                        elif "ph" == lower_key or lower_key.endswith("_ph") or "ph_" in lower_key:
                            kwargs[key] = round(rng.uniform(7.5, 8.6), 2)
                        elif "temperature" in lower_key or "temp" in lower_key:
                            kwargs[key] = round(rng.uniform(26, 30), 1)
                        elif "salinity" in lower_key:
                            kwargs[key] = round(rng.uniform(20, 32), 1)

                    PondReading.objects.create(**kwargs)
                    pond_readings_created += 1

        sensor_kwargs = build_kwargs(SensorReading, seed_index=1, status="normal", measured_at=now, relations={Farm: farm, Pond: ponds[0]})
        SensorReading.objects.create(**sensor_kwargs)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded 1 farm, {len(ponds)} ponds, {pond_readings_created} pond readings, 1 sensor reading."
            )
        )
        self.stdout.write(
            self.style.NOTICE("示範資料：1 號池最近 2 天的 PondReading.status 會是 danger。")
        )
