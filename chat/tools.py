from datetime import datetime, timedelta

from django.apps import apps
from django.db.models import Q
from django.utils import timezone


def _model(name: str):
    try:
        return apps.get_model("pages", name)
    except LookupError as exc:
        raise RuntimeError(
            f"pages.{name} model not found. Make sure the pages app is in INSTALLED_APPS."
        ) from exc


def _fields(model) -> set[str]:
    return {field.name for field in model._meta.fields}


def _field_value(obj, name: str):
    value = getattr(obj, name, None)
    if isinstance(value, datetime):
        value = timezone.localtime(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def _public_field_dict(obj, skip: set[str] | None = None) -> dict:
    skip = skip or set()
    data = {}
    for field in obj._meta.fields:
        if field.name in skip:
            continue
        value = _field_value(obj, field.name)
        data[field.name] = str(value) if field.is_relation and value is not None else value
    return data


def _order_by_latest(queryset, model):
    for field in ("measured_at", "timestamp", "created_at", "updated_at", "time"):
        if field in _fields(model):
            return queryset.order_by(f"-{field}")
    return queryset.order_by("-id")


def _rounded(value, digits: int = 2):
    if value is None:
        return None
    return round(float(value), digits)


def _reading_summary(readings) -> dict:
    items = list(readings)
    if not items:
        return {
            "count": 0,
            "latest": None,
            "average_dissolved_oxygen_mg_l": None,
            "min_dissolved_oxygen_mg_l": None,
            "max_dissolved_oxygen_mg_l": None,
            "danger_count": 0,
        }

    oxygen_values = [
        getattr(item, "dissolved_oxygen_mg_l", None)
        for item in items
        if getattr(item, "dissolved_oxygen_mg_l", None) is not None
    ]
    return {
        "count": len(items),
        "latest": _public_field_dict(items[0], skip={"pond"}),
        "average_dissolved_oxygen_mg_l": _rounded(sum(oxygen_values) / len(oxygen_values)) if oxygen_values else None,
        "min_dissolved_oxygen_mg_l": _rounded(min(oxygen_values)) if oxygen_values else None,
        "max_dissolved_oxygen_mg_l": _rounded(max(oxygen_values)) if oxygen_values else None,
        "danger_count": sum(1 for item in items if getattr(item, "status", None) == "danger"),
    }


def _find_pond(pond: str):
    Pond = _model("Pond")
    pond_fields = _fields(Pond)
    pond = str(pond)
    query = Q()

    if "code" in pond_fields:
        query |= Q(code__iexact=pond) | Q(code__icontains=pond)
    if "name" in pond_fields:
        query |= Q(name__iexact=pond) | Q(name__icontains=pond)
    if pond.isdigit():
        query |= Q(id=int(pond))

    digits = "".join(ch for ch in pond if ch.isdigit())
    if digits and digits != pond:
        if "code" in pond_fields:
            query |= Q(code__iexact=digits) | Q(code__icontains=digits)
        if "name" in pond_fields:
            query |= Q(name__icontains=digits)
        query |= Q(id=int(digits))

    result = Pond.objects.filter(query).first() if query else None
    if result is None:
        raise ValueError(f"找不到池塘：{pond}")
    return result


def _pond_label(pond) -> dict:
    farm = getattr(pond, "farm", None)
    return {
        "id": getattr(pond, "id", None),
        "farm": str(farm) if farm is not None else None,
        "code": getattr(pond, "code", None),
        "name": getattr(pond, "name", None),
    }


def list_ponds() -> dict:
    Pond = _model("Pond")
    queryset = Pond.objects.all().order_by("id")
    if "farm" in _fields(Pond):
        queryset = queryset.select_related("farm")

    ponds = [_pond_label(pond) for pond in queryset]
    return {"count": len(ponds), "ponds": ponds}


def get_water_quality_history(pond: str, days: int = 7) -> dict:
    PondReading = _model("PondReading")
    pond_obj = _find_pond(pond)
    days = max(1, min(int(days or 7), 90))

    readings = PondReading.objects.filter(pond=pond_obj)
    reading_fields = _fields(PondReading)
    time_field = next(
        (
            field
            for field in ("measured_at", "timestamp", "created_at", "updated_at", "time")
            if field in reading_fields
        ),
        None,
    )
    if time_field:
        readings = readings.filter(**{f"{time_field}__gte": timezone.now() - timedelta(days=days)})

    readings = list(_order_by_latest(readings, PondReading)[:100])
    return {
        "pond": _pond_label(pond_obj),
        "days": days,
        "summary": _reading_summary(readings),
        "recent_readings": [
            _public_field_dict(reading, skip={"pond"})
            for reading in readings[:12]
        ],
        "units": {
            "water_temperature_c": "°C",
            "dissolved_oxygen_mg_l": "mg/L",
            "salinity_ppt": "ppt",
            "ph": "pH",
        },
    }


def check_thresholds() -> dict:
    PondReading = _model("PondReading")
    if "status" not in _fields(PondReading):
        return {"error": "PondReading.status field not found."}

    readings = PondReading.objects.filter(status="danger").select_related("pond")
    readings = _order_by_latest(readings, PondReading)[:100]

    danger_items = []
    seen_ponds = set()
    for reading in readings:
        pond = getattr(reading, "pond", None)
        pond_id = getattr(pond, "id", None)
        if pond_id in seen_ponds:
            continue
        seen_ponds.add(pond_id)
        danger_items.append(
            {
                "pond": _pond_label(pond) if pond is not None else None,
                "reading": _public_field_dict(reading, skip={"pond"}),
            }
        )

    return {"count": len(danger_items), "danger_ponds": danger_items}


def get_latest_sensor() -> dict:
    SensorReading = _model("SensorReading")
    latest = _order_by_latest(SensorReading.objects.all(), SensorReading).first()
    if latest is None:
        return {"error": "SensorReading has no data."}
    return {
        "sensor": _public_field_dict(latest),
        "units": {
            "water_quality": "score",
            "humidity": "%",
            "air_temperature_c": "°C",
            "water_temperature_c": "°C",
            "illuminance_lux": "lux",
        },
    }


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_ponds",
            "description": "列出目前資料庫有哪些 Pond，包含 farm、code、name。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_water_quality_history",
            "description": "查詢指定池塘最近 N 天的 PondReading 水質紀錄。",
            "parameters": {
                "type": "object",
                "properties": {
                    "pond": {
                        "type": "string",
                        "description": "池塘代碼、名稱或 id，例如 1、1 號池、A1。",
                    },
                    "days": {"type": "integer", "description": "最近幾天，預設 7。"},
                },
                "required": ["pond"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_thresholds",
            "description": "列出 PondReading.status='danger' 的池塘，直接使用既有 status 欄位。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_latest_sensor",
            "description": "取得最新一筆 SensorReading，也就是 dashboard 即時站台資料。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


_TOOL_REGISTRY = {
    "list_ponds": list_ponds,
    "get_water_quality_history": get_water_quality_history,
    "check_thresholds": check_thresholds,
    "get_latest_sensor": get_latest_sensor,
}


def dispatch(name: str, arguments: dict) -> dict:
    fn = _TOOL_REGISTRY.get(name)
    if fn is None:
        return {"error": f"unknown tool: {name}"}
    try:
        return fn(**arguments)
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}
