from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Trip(models.Model):
    STATUS_CHOICES = [
        ("planned", "Planned"),
        ("active", "Active"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    current_location = models.CharField(max_length=255)
    pickup_location = models.CharField(max_length=255)
    dropoff_location = models.CharField(max_length=255)
    current_cycle_used = models.FloatField(
        default=0, help_text="Hours used in current 70-hour cycle"
    )

    current_coords = models.JSONField(
        default=list, help_text="[lat, lng] coordinates for current location"
    )
    pickup_coords = models.JSONField(
        default=list, help_text="[lat, lng] coordinates for pickup location"
    )
    dropoff_coords = models.JSONField(
        default=list, help_text="[lat, lng] coordinates for dropoff location"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="planned")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Trip {self.id}: {self.pickup_location} to {self.dropoff_location}"

    @property
    def remaining_cycle_hours(self):
        """Calculate remaining hours in 70-hour cycle"""
        return max(0, 70 - self.current_cycle_used)

    def get_coordinates_dict(self):
        """Standardized coordinates access"""
        return {
            "current": self.current_coords,
            "pickup": self.pickup_coords,
            "dropoff": self.dropoff_coords,
        }

    def can_add_activity(self):
        """Check if trip can accept new activities"""
        return self.status == "active"

    def get_current_eld_log(self):
        """Get today's ELD log"""
        today = timezone.now().date()
        return self.eld_logs.filter(date=today).first()


class RouteData(models.Model):
    trip = models.OneToOneField(
        Trip, on_delete=models.CASCADE, related_name="route_data"
    )

    total_distance = models.FloatField(help_text="Total distance in miles")
    total_driving_time = models.FloatField(help_text="Hours of driving only")
    eta = models.DateTimeField(help_text="Estimated arrival time")
    optimized_route = models.JSONField(default=list)

    required_rest_periods = models.IntegerField(default=0)
    required_breaks = models.IntegerField(default=0)
    fuel_stops = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)


class ELDLog(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="eld_logs")

    day_number = models.IntegerField()
    date = models.DateField()
    total_miles = models.FloatField()
    segments = models.JSONField(
        default=list,
        help_text="List of activity segments with start_time/end_time fields",
    )
    summary = models.JSONField(default=dict)

    class Meta:
        ordering = ["day_number"]
        unique_together = ["trip", "day_number"]

    def __str__(self):
        return f"Day {self.day_number} - Trip {self.trip.id}"

    def get_driving_time(self):
        """Calculate total driving time from segments"""
        return sum(
            segment.get("duration", 0)
            for segment in self.segments
            if segment.get("status") == "driving"
        )

    def get_on_duty_time(self):
        """Calculate total on-duty time"""
        return sum(
            segment.get("duration", 0)
            for segment in self.segments
            if segment.get("status") in ["driving", "on-duty"]
        )

    def get_off_duty_time(self):
        """Calculate total off-duty time"""
        return sum(
            segment.get("duration", 0)
            for segment in self.segments
            if segment.get("status") in ["off-duty", "sleeper"]
        )
