import logging
import requests
import json
from django.utils import timezone

logger = logging.getLogger(__name__)


class OSRMService:

    @staticmethod
    def calculate_route(coordinates):
        try:
            if not coordinates or not all(coordinates.values()):
                raise ValueError("Invalid coordinates provided")

            for key, coord in coordinates.items():
                if not isinstance(coord, (list, tuple)) or len(coord) != 2:
                    raise ValueError(f"Invalid coordinate format for {key}: {coord}")

            waypoints = [
                coordinates["current"],
                coordinates["pickup"],
                coordinates["dropoff"],
            ]
            coords_str = ";".join([f"{lon},{lat}" for lat, lon in waypoints])

            url = f"http://router.project-osrm.org/route/v1/driving/{coords_str}"
            params = {"overview": "full", "geometries": "geojson", "steps": "true"}

            logger.info(f"Calling OSRM API: {url}")
            response = requests.get(url, params=params, timeout=10)
            if response.status_code != 200:
                logger.warning(f"OSRM HTTP error: {response.status_code}")
                return OSRMService._fallback_route(coordinates)

            try:
                data = response.json()
            except json.JSONDecodeError as e:
                logger.error(f"OSRM returned invalid JSON: {e}")
                return OSRMService._fallback_route(coordinates)

            if data.get("code") != "Ok":
                logger.warning(
                    f"OSRM returned error: {data.get('message', 'Unknown error')}"
                )
                return OSRMService._fallback_route(coordinates)

            if not data.get("routes") or len(data["routes"]) == 0:
                logger.warning("OSRM returned no routes")
                return OSRMService._fallback_route(coordinates)

            route = data["routes"][0]

            if "distance" not in route or "duration" not in route:
                logger.warning("OSRM route missing distance or duration")
                return OSRMService._fallback_route(coordinates)

            result = {
                "distance": route["distance"] / 1609.34,  # meters to miles
                "duration": route["duration"] / 3600,  # seconds to hours
                "coordinates": OSRMService._extract_coordinates(route),
                "source": "osrm",
            }

            logger.info(
                f"OSRM success: {result['distance']:.1f} miles, {result['duration']:.1f} hours"
            )
            return result

        except requests.exceptions.Timeout:
            logger.error("OSRM request timeout")
            return OSRMService._fallback_route(coordinates)
        except requests.exceptions.ConnectionError:
            logger.error("OSRM connection error")
            return OSRMService._fallback_route(coordinates)
        except Exception as e:
            logger.error(f"Unexpected OSRM error: {str(e)}")
            return OSRMService._fallback_route(coordinates)

    @staticmethod
    def _fallback_route(coordinates):
        """Fallback route calculation menggunakan Haversine"""
        logger.info("Using fallback route calculation")

        try:
            from math import radians, sin, cos, sqrt, atan2

            # Calculate distance using Haversine
            current = coordinates["current"]
            pickup = coordinates["pickup"]
            dropoff = coordinates["dropoff"]

            # Current to Pickup distance
            lat1, lon1 = radians(current[0]), radians(current[1])
            lat2, lon2 = radians(pickup[0]), radians(pickup[1])
            dlat1 = lat2 - lat1
            dlon1 = lon2 - lon1
            a1 = sin(dlat1 / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon1 / 2) ** 2
            c1 = 2 * atan2(sqrt(a1), sqrt(1 - a1))
            distance1 = 3958.8 * c1  # miles

            # Pickup to Dropoff distance
            lat1, lon1 = radians(pickup[0]), radians(pickup[1])
            lat2, lon2 = radians(dropoff[0]), radians(dropoff[1])
            dlat2 = lat2 - lat1
            dlon2 = lon2 - lon1
            a2 = sin(dlat2 / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon2 / 2) ** 2
            c2 = 2 * atan2(sqrt(a2), sqrt(1 - a2))
            distance2 = 3958.8 * c2  # miles

            total_distance = distance1 + distance2
            total_duration = total_distance / 50  # Assume 50 mph average speed

            # Generate simple straight-line coordinates
            coordinates_list = [
                current,
                [
                    current[0] + (pickup[0] - current[0]) * 0.25,
                    current[1] + (pickup[1] - current[1]) * 0.25,
                ],
                [
                    current[0] + (pickup[0] - current[0]) * 0.5,
                    current[1] + (pickup[1] - current[1]) * 0.5,
                ],
                [
                    current[0] + (pickup[0] - current[0]) * 0.75,
                    current[1] + (pickup[1] - current[1]) * 0.75,
                ],
                pickup,
                [
                    pickup[0] + (dropoff[0] - pickup[0]) * 0.25,
                    pickup[1] + (dropoff[1] - pickup[1]) * 0.25,
                ],
                [
                    pickup[0] + (dropoff[0] - pickup[0]) * 0.5,
                    pickup[1] + (dropoff[1] - pickup[1]) * 0.5,
                ],
                [
                    pickup[0] + (dropoff[0] - pickup[0]) * 0.75,
                    pickup[1] + (dropoff[1] - pickup[1]) * 0.75,
                ],
                dropoff,
            ]

            return {
                "distance": total_distance,
                "duration": total_duration,
                "coordinates": coordinates_list,
                "source": "fallback", 
                "warning": "Using estimated route (OSRM service unavailable)",
            }

        except Exception as e:
            logger.error(f"Fallback calculation failed: {str(e)}")
            return {
                "distance": 100.0,
                "duration": 2.0,
                "coordinates": [
                    coordinates["current"],
                    coordinates["pickup"],
                    coordinates["dropoff"],
                ],
                "source": "fixed_fallback",
                "warning": "Using fixed route values",
            }

    @staticmethod
    def _extract_coordinates(route):
        """Extract coordinates from OSRM response"""
        coordinates = []
        try:
            for leg in route["legs"]:
                for step in leg["steps"]:
                    step_coords = step["geometry"]["coordinates"]
                    for lon, lat in step_coords[::5]:  # Sample every 5th point
                        coordinates.append([lat, lon])
        except Exception as e:
            logger.error(f"Error extracting coordinates: {str(e)}")
            # Return basic coordinates
            coordinates = [[40.0, -74.0], [41.0, -75.0], [42.0, -76.0]]

        return coordinates
