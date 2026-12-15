from ai_assistant import extract_landslide_info, get_missing_info,get_questions,collect_missing_info,validate_report,convert_date

message = """
Yesterday, heavy rainfall caused a landslide. The road is partially blocked.
"""

result = extract_landslide_info(message)
result["date"] = convert_date(result["date"])
print("Missing details: ")
missing = (get_missing_info(result))
print(collect_missing_info(result , missing))
error = validate_report(result)
print(error)
print(convert_date(result["date"]))