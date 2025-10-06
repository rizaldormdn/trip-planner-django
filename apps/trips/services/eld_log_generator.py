class ELDLogGenerator:
    def generate_logs(self, trip, total_driving_hours, total_distance):
        day1_hours = total_driving_hours * 0.6
        day2_hours = total_driving_hours * 0.4

        return [
            self._create_day_log(1, day1_hours, total_distance * 0.6),
            self._create_day_log(2, day2_hours, total_distance * 0.4),
        ]
