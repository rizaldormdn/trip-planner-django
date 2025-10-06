"""
Federal Motor Carrier Safety Administration (FMCSA) Hours of Service Rules
"""


class HOSRules:
    """Hours of Service regulations for property-carrying drivers"""

    # Daily limits
    MAX_DRIVING_HOURS_PER_DAY = 11
    MAX_ON_DUTY_HOURS_PER_DAY = 14
    MIN_OFF_DUTY_HOURS = 10

    # Break requirements
    BREAK_REQUIRED_AFTER_HOURS = 8
    BREAK_DURATION_HOURS = 0.5  # 30 minutes

    # Cycle limits
    MAX_CYCLE_HOURS = 70  # 70 hours in 8 days

    # Other requirements
    MILES_PER_FUEL_STOP = 1000

    # Valid duty statuses
    VALID_STATUSES = ["off-duty", "sleeper", "driving", "on-duty"]

    # Activity to status mapping
    ACTIVITY_STATUS_MAP = {
        "coffee_break": "off-duty",
        "lunch_break": "off-duty",
        "rest_stop": "off-duty",
        "fuel_stop": "on-duty",
        "toilet_break": "on-duty",
        "traffic_delay": "driving",
        "custom": "on-duty",
    }
