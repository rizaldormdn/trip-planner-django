from django.utils import timezone
from datetime import timedelta


class TripCalculator:
    """Handle semua perhitungan trip: route + ELD + compliance dengan perhitungan BENAR"""

    def calculate_complete_trip(
        self, current_loc, pickup_loc, dropoff_loc, cycle_used=0
    ):
        route_data = self._calculate_route(current_loc, pickup_loc, dropoff_loc)
        compliance_data = self._calculate_compliance_data(route_data, cycle_used)
        eld_logs = self._generate_eld_logs(route_data, cycle_used, compliance_data)

        return {
            "route_data": {
                **route_data,
                **compliance_data, 
            },
            "eld_logs": eld_logs,
            "violations": compliance_data["violations"],
            "warnings": compliance_data["warnings"],
        }

    def _calculate_route(self, current_loc, pickup_loc, dropoff_loc):
        from .OSRM_service import OSRMService

        return OSRMService.calculate_route(
            {"current": current_loc, "pickup": pickup_loc, "dropoff": dropoff_loc}
        )

    def _calculate_compliance_data(self, route_data, cycle_used):
        total_driving = route_data["duration"]
        total_distance = route_data["distance"]

        violations = []
        warnings = []
        required_rest_periods = int(total_driving / 11)
        if total_driving <= 8:
            required_breaks = 0
        else:
            required_breaks = 1 + int((total_driving - 8) / 4)

        fuel_stops = max(0, int((total_distance - 500) / 1000))

        if total_driving > 11:
            violations.append(
                f"Exceeds 11-hour daily driving limit: {total_driving:.1f} hours"
            )

        total_cycle_after_trip = cycle_used + total_driving
        if total_cycle_after_trip > 70:
            violations.append(
                f"Exceeds 70-hour cycle limit: {total_cycle_after_trip:.1f} hours total"
            )

        if total_driving > 10:
            warnings.append("Approaching 11-hour daily driving limit")
        if total_cycle_after_trip > 60:
            warnings.append("Approaching 70-hour cycle limit")

        return {
            "required_rest_periods": required_rest_periods,
            "required_breaks": required_breaks,
            "fuel_stops": fuel_stops,
            "violations": violations,
            "warnings": warnings,
        }

    def _generate_eld_logs(self, route_data, cycle_used, compliance_data):
        """Generate ELD logs dengan distribusi yang BENAR"""
        total_driving = route_data["duration"]
        total_distance = route_data["distance"]

        logs = []
        remaining_hours = total_driving
        remaining_miles = total_distance
        current_cycle = cycle_used
        day_number = 1

        while remaining_hours > 0 and day_number <= 8:  # Max 8 days in cycle
            # Max 11 hours driving per day
            day_hours = min(11, remaining_hours)
            day_miles = total_distance * (day_hours / total_driving)

            remaining_hours -= day_hours
            remaining_miles -= day_miles

            day_cycle_used = current_cycle + day_hours
            day_cycle_remaining = max(0, 70 - day_cycle_used)

            day_violations = []
            day_warnings = []

            if day_hours > 11:
                day_violations.append("Exceeds 11-hour daily driving limit")
            elif day_hours > 10:
                day_warnings.append("Approaching 11-hour daily driving limit")

            if day_cycle_used > 70:
                day_violations.append("Exceeds 70-hour cycle limit")
            elif day_cycle_used > 60:
                day_warnings.append("Approaching 70-hour cycle limit")

            segments = []
            if day_number == 1:
                segments.append(
                    {
                        "status": "on-duty",
                        "activity": "Pre-trip inspection",
                        "start_time": 8.0,
                        "end_time": 8.5,
                        "duration": 0.5,
                    }
                )

            segments.append(
                {
                    "status": "driving",
                    "activity": f"Driving segment {day_number}",
                    "start_time": 8.5 if day_number == 1 else 8.0,
                    "end_time": (8.5 if day_number == 1 else 8.0) + day_hours,
                    "duration": day_hours,
                }
            )

            logs.append(
                {
                    "day_number": day_number,
                    "date": (timezone.now() + timedelta(days=day_number - 1)).date(),
                    "total_miles": day_miles,
                    "segments": segments,
                    "summary": {
                        "total_driving_hours": day_hours,
                        "total_on_duty_hours": day_hours
                        + (0.5 if day_number == 1 else 0),
                        "total_off_duty_hours": 24.0
                        - (day_hours + (0.5 if day_number == 1 else 0)),
                        "cycle_used": day_cycle_used,
                        "cycle_remaining": day_cycle_remaining,
                        "violations": day_violations,
                        "warnings": day_warnings,
                    },
                }
            )

            current_cycle = day_cycle_used
            day_number += 1

        return logs
