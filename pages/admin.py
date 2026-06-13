from django.contrib import admin

from .models import Farm, Pond, PondReading, SensorReading


@admin.register(Farm)
class FarmAdmin(admin.ModelAdmin):
    list_display = ("name", "location")
    search_fields = ("name", "location")


@admin.register(Pond)
class PondAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "farm", "species")
    list_filter = ("farm", "species")
    search_fields = ("code", "name", "farm__name")


@admin.register(PondReading)
class PondReadingAdmin(admin.ModelAdmin):
    list_display = (
        "pond",
        "measured_at",
        "water_temperature_c",
        "ph",
        "dissolved_oxygen_mg_l",
        "salinity_ppt",
        "status",
    )
    list_filter = ("status", "pond")
    date_hierarchy = "measured_at"


@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    list_display = (
        "measured_at",
        "water_quality",
        "humidity",
        "air_temperature_c",
        "water_temperature_c",
        "illuminance_lux",
        "status",
    )
    list_filter = ("status",)
    date_hierarchy = "measured_at"
