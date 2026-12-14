from firebase_manager import read_data
from rapidfuzz import fuzz
from datetime import datetime


def get_existing_reports():
    reports = read_data()
    if reports is None:
        return []
    return [report for report in reports.values() if isinstance(report, dict)]


def compare_description(new_description, old_description):
    score = fuzz.ratio(new_description.lower(), old_description.lower())
    return score


def compare_location(new_location, old_location):
    score = fuzz.ratio(new_location.lower().strip(),
                       old_location.lower().strip())
    return score


def compare_dates(new_date, old_date):
    date1 = datetime.strptime(new_date, "%Y-%m-%d")
    date2 = datetime.strptime(old_date, "%Y-%m-%d")
    difference = abs((date1 - date2).days)
    return difference


def is_possible_duplicate(new_report, old_report):
    description_score = compare_description(
        new_report["description"], old_report["description"])
    location_score = compare_location(
        new_report["location"], old_report["location"])
    date_score = compare_dates(new_report["date"], old_report["date"])
    if (description_score >= 70 and location_score >= 85 and date_score <= 3):
        return True

    return False


def find_duplicates(new_report):
    existing_reports = get_existing_reports()
    possible_duplicates = []
    for old_report in existing_reports:
        if old_report.get("id") == new_report.get("id"):
            continue

        try:
            if is_possible_duplicate(new_report, old_report):
                possible_duplicates.append(old_report)

        except (KeyError, TypeError, ValueError):
            continue
    return possible_duplicates
