from firebase_manager import read_data
from datetime import date
def get_all_data():
    report = read_data()
    if report is None:
        return []
    return list(report.values())

def today_report():
    reports = get_all_data()
    today = date.today().isoformat()
    count = 0
    for report in reports:
        if report["date"] == today:
            count += 1

    return count

def get_district_summary():
    reports = get_all_data()

    district_counts = {}

    for report in reports:
        district = report.get("district")

        if not district:
            continue

        if district not in district_counts:
            district_counts[district] = 0

        district_counts[district] += 1

    return district_counts


def get_high_severity_reports():
    reports = get_all_data()

    high_reports = []

    for report in reports:
        if report["severity"] == "High":
            high_reports.append(report)

    return high_reports