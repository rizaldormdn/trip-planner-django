from django.core.management.base import BaseCommand
from trips.models import Trip, RouteData, ELDLog
from django.utils import timezone
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Seed the database with sample trip data'

    def handle(self, *args, **options):
        self.stdout.write('Seeding database...')
        
        # Hapus data existing (optional)
        Trip.objects.all().delete()
        
        # Sample trips data
        sample_trips = [
            {
                'current_location': 'Los Angeles, CA',
                'pickup_location': 'Phoenix, AZ',
                'dropoff_location': 'Dallas, TX',
                'current_cycle_used': 5.5
            },
            {
                'current_location': 'Chicago, IL', 
                'pickup_location': 'St. Louis, MO',
                'dropoff_location': 'Atlanta, GA',
                'current_cycle_used': 12.0
            },
            {
                'current_location': 'Seattle, WA',
                'pickup_location': 'Portland, OR',
                'dropoff_location': 'San Francisco, CA',
                'current_cycle_used': 8.2
            }
        ]

        for i, trip_data in enumerate(sample_trips, 1):
            # Create trip
            trip = Trip.objects.create(**trip_data)
            
            # Create route data
            route_data = RouteData.objects.create(
                trip=trip,
                total_distance=1245 if i == 1 else 875 if i == 2 else 680,
                total_driving_time=24.9 if i == 1 else 17.5 if i == 2 else 13.6,
                total_trip_time=35.2 if i == 1 else 25.8 if i == 2 else 19.2,
                eta=(timezone.now() + timedelta(days=3)).strftime('%Y-%m-%d %H:%M'),
                optimized_route=[
                    [34.0522, -118.2437],  # LA
                    [33.4484, -112.0740],  # Phoenix  
                    [32.7767, -96.7970]    # Dallas
                ] if i == 1 else [
                    [41.8781, -87.6298],   # Chicago
                    [38.6270, -90.1994],   # St. Louis
                    [33.7490, -84.3880]    # Atlanta
                ] if i == 2 else [
                    [47.6062, -122.3321],  # Seattle
                    [45.5152, -122.6784],  # Portland  
                    [37.7749, -122.4194]   # San Francisco
                ]
            )

            # Create ELD logs (3 days per trip)
            for day in range(1, 4):
                eld_log = ELDLog.objects.create(
                    trip=trip,
                    day_number=day,
                    date=(timezone.now() + timedelta(days=day-1)).strftime('%Y-%m-%d'),
                    total_miles=415 if i == 1 else 292 if i == 2 else 227,
                    segments=self.generate_segments(day, i),
                    summary=self.generate_summary(day, i, trip.current_cycle_used),
                    violations=self.generate_violations(day, i),
                    warnings=self.generate_warnings(day, i)
                )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully seeded {len(sample_trips)} trips with data!')
        )

    def generate_segments(self, day, trip_index):
        """Generate sample ELD segments"""
        base_segments = [
            {
                'status': 'off-duty',
                'startHour': 0,
                'endHour': 8
            },
            {
                'status': 'driving', 
                'startHour': 8,
                'endHour': 16
            },
            {
                'status': 'on-duty',
                'startHour': 16,
                'endHour': 17
            },
            {
                'status': 'off-duty',
                'startHour': 17, 
                'endHour': 24
            }
        ]
        
        # Modify based on day and trip
        if day == 2:
            base_segments[1]['endHour'] = 17  # Longer driving on day 2
            base_segments[2]['startHour'] = 17
            base_segments[2]['endHour'] = 18
            base_segments[3]['startHour'] = 18
            
        return base_segments

    def generate_summary(self, day, trip_index, cycle_used):
        """Generate summary data"""
        driving_hours = 8.0 if day == 1 else 9.0 if day == 2 else 7.5
        on_duty_hours = driving_hours + 1.0  # +1 hour for stops
        
        return {
            'totalDriving': driving_hours,
            'totalOnDuty': on_duty_hours,
            'requiredRest': 10,
            'cycleRemaining': max(0, 70 - cycle_used - (day * on_duty_hours))
        }

    def generate_violations(self, day, trip_index):
        """Generate violations if any"""
        violations = []
        if day == 2 and trip_index == 2:  # Simulate violation for trip 2, day 2
            violations.append("Exceeded 11-hour driving limit")
        return violations

    def generate_warnings(self, day, trip_index):
        """Generate warnings"""
        warnings = []
        if day == 1:
            warnings.append("Approaching 11-hour driving limit")
        if trip_index == 2 and day >= 2:
            warnings.append("Low cycle remaining hours")
        return warnings