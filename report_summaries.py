from datetime import datetime
from zoneinfo import ZoneInfo

from firebase_manager import read_data


NEPAL_TZ = ZoneInfo("Asia/Kathmandu")


def get_all_data():
    report = read_data()

    if not isinstance(report, dict):
        return []

    return [
        value for value in report.values()
        if isinstance(value, dict)
    ]


def today_report():
    reports = get_all_data()
    today = datetime.now(NEPAL_TZ).date().isoformat()

    count = 0

    for report in reports:
        report_date = str(report.get("date", "")).strip()

        if report_date[:10] == today:
            count += 1

    return count


def get_district_summary():
    reports = get_all_data()
    district_counts = {}

    for report in reports:
        district = report.get("district")

        if not isinstance(district, str) or not district.strip():
            continue

        district = district.strip().title()
        district_counts[district] = district_counts.get(district, 0) + 1

    return district_counts


def get_high_severity_reports():
    reports = get_all_data()
    high_reports = []

    for report in reports:
        severity = str(report.get("severity", "")).strip().lower()

        if severity == "high":
            high_reports.append(report)

    return high_reports
