from django.db import models


class Farm(models.Model):
    name = models.CharField(max_length=100, unique=True)
    location = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Pond(models.Model):
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="ponds")
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    species = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code", "id"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class PondReading(models.Model):
    STATUS_CHOICES = (
        ("normal", "Normal"),
        ("warning", "Warning"),
        ("danger", "Danger"),
    )

    pond = models.ForeignKey(Pond, on_delete=models.CASCADE, related_name="readings")
    measured_at = models.DateTimeField(db_index=True)
    water_temperature_c = models.FloatField()
    ph = models.FloatField()
    dissolved_oxygen_mg_l = models.FloatField()
    salinity_ppt = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="normal", db_index=True)
    alert_message = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-measured_at"]
        indexes = [
            models.Index(fields=["pond", "-measured_at"]),
            models.Index(fields=["status", "-measured_at"]),
        ]

    def __str__(self):
        return f"{self.pond} @ {self.measured_at:%Y-%m-%d %H:%M}"


class SensorReading(models.Model):
    STATUS_CHOICES = (
        ("normal", "Normal"),
        ("warning", "Warning"),
        ("danger", "Danger"),
    )

    measured_at = models.DateTimeField(db_index=True)
    water_quality = models.FloatField(help_text="Station water quality score")
    humidity = models.FloatField(help_text="Humidity percent")
    air_temperature_c = models.FloatField(help_text="Air temperature in Celsius")
    water_temperature_c = models.FloatField(help_text="Water temperature in Celsius")
    illuminance_lux = models.FloatField(help_text="Illuminance in lux")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="normal")

    class Meta:
        ordering = ["-measured_at"]

    def __str__(self):
        return f"Sensor @ {self.measured_at:%Y-%m-%d %H:%M}"
