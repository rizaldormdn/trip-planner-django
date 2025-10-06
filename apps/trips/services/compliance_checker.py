class ComplianceChecker:
    def check_compliance(self, driving_hours, cycle_used):
        violations = []
        if driving_hours > 11:
            violations.append("Exceeds 11-hour daily limit")
        if cycle_used + driving_hours > 70:
            violations.append("Exceeds 70-hour cycle")
        return violations
