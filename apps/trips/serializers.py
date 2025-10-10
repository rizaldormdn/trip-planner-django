from rest_framework import serializers
from .models import Trip, RouteData, ELDLog
from .services.OSRM_service import OSRMService
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class TripCreateSerializer(serializers.ModelSerializer):
    coordinates = serializers.JSONField(required=True)

    class Meta:
        model = Trip
        fields = [
            "current_location",
            "pickup_location",
            "dropoff_location",
            "current_cycle_used",
            "coordinates",
        ]
 
    def create(self, validated_data):
        coordinates = validated_data.pop("coordinates")
        trip = Trip.objects.create(
            current_location=validated_data["current_location"],
            pickup_location=validated_data["pickup_location"],
            dropoff_location=validated_data["dropoff_location"],
            current_cycle_used=validated_data["current_cycle_used"],
            current_coords=coordinates["current"],
            pickup_coords=coordinates["pickup"],
            dropoff_coords=coordinates["dropoff"],
            status="active",
        )
        try:
            from .services.trip_calculator import TripCalculator

            calculator = TripCalculator()
            result = calculator.calculate_complete_trip(
                current_loc=coordinates["current"],
                pickup_loc=coordinates["pickup"],
                dropoff_loc=coordinates["dropoff"],
                cycle_used=trip.current_cycle_used,
            )
            from .models import RouteData

            RouteData.objects.create(
                trip=trip,
                total_distance=result["route_data"]["distance"],
                total_driving_time=result["route_data"]["duration"],
                eta=timezone.now()
                + timedelta(hours=result["route_data"]["duration"] + 2),
                optimized_route=result["route_data"]["coordinates"],
                required_rest_periods=result["route_data"]["required_rest_periods"],
                required_breaks=result["route_data"]["required_breaks"],
                fuel_stops=result["route_data"]["fuel_stops"],
            )

            from .models import ELDLog

            for log_data in result["eld_logs"]:
                ELDLog.objects.create(trip=trip, **log_data)

        except Exception as e:
            logger.error(f"Route calculation failed: {e}")

        return trip

    def _generate_detailed_eld_logs(self, trip, route_info):
        from .models import ELDLog
        from django.utils import timezone
        from datetime import timedelta

        total_driving = route_info["duration"]
        total_distance = route_info["distance"]
        day1_log = ELDLog.objects.create(
            trip=trip,
            day_number=1,
            date=timezone.now().date(),
            total_miles=total_distance * 0.6,
            segments=[
                {
                    "status": "on-duty",
                    "activity": "Pre-trip inspection",
                    "start_time": 11.8,
                    "end_time": 12.3,
                    "duration": 0.5,
                },
                {
                    "status": "off-duty",
                    "activity": "Coffee break",
                    "start_time": 12.3,
                    "end_time": 12.8,
                    "duration": 0.5,
                },
            ],
            summary={
                "total_driving_hours": 0,
                "total_on_duty_hours": 0.5,
                "total_off_duty_hours": 23.5,
                "cycle_used": trip.current_cycle_used + 0.5,
                "cycle_remaining": 70 - (trip.current_cycle_used + 0.5),
                "violations": [],
                "warnings": [],
            },
        )

        if total_driving > 11:
            ELDLog.objects.create(
                trip=trip,
                day_number=2,
                date=(timezone.now() + timedelta(days=1)).date(),
                total_miles=total_distance * 0.4,
                segments=[],
                summary={
                    "total_driving_hours": 0,
                    "total_on_duty_hours": 0,
                    "total_off_duty_hours": 24.0,
                    "cycle_used": trip.current_cycle_used,
                    "cycle_remaining": 70 - trip.current_cycle_used,
                    "violations": [],
                    "warnings": [],
                },
            )


class TripResponseSerializer(serializers.ModelSerializer):
    route_data = serializers.SerializerMethodField()
    eld_logs = serializers.SerializerMethodField()
    coordinates = serializers.SerializerMethodField()
    remaining_cycle_hours = serializers.ReadOnlyField()

    class Meta:
        model = Trip
        fields = [
            "id",
            "current_location",
            "pickup_location",
            "dropoff_location",
            "current_cycle_used",
            "remaining_cycle_hours",
            "status",
            "created_at",
            "updated_at",
            "coordinates",
            "route_data",
            "eld_logs",
        ]

    def get_route_data(self, obj):
        if hasattr(obj, "route_data"):
            return {
                "total_distance": obj.route_data.total_distance,
                "total_driving_time": obj.route_data.total_driving_time,
                "eta": obj.route_data.eta,
                "required_rest_periods": obj.route_data.required_rest_periods,
                "required_breaks": obj.route_data.required_breaks,
                "fuel_stops": obj.route_data.fuel_stops,
                "optimized_route": obj.route_data.optimized_route,
            }
        return None

    def get_eld_logs(self, obj):
        logs = obj.eld_logs.all().order_by("day_number")
        return [
            {
                "day_number": log.day_number,
                "date": log.date.isoformat() if log.date else None,
                "total_miles": log.total_miles,
                "segments": log.segments,
                "summary": log.summary,
                "violations": log.summary.get("violations", []) if log.summary else [],
                "warnings": log.summary.get("warnings", []) if log.summary else [],
                "cycle_used": log.summary.get("cycle_used", 0) if log.summary else 0,
                "cycle_remaining": (
                    log.summary.get("cycle_remaining", 70) if log.summary else 70
                ),
            }
            for log in logs
        ]

    def get_coordinates(self, obj):
        return {
            "current": obj.current_coords,
            "pickup": obj.pickup_coords,
            "dropoff": obj.dropoff_coords,
        }
