
from google import genai
from dotenv import load_dotenv
from datetime import date, timedelta, datetime
import os
import json
import streamlit as st

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = None

if not api_key:
    raise ValueError("GEMINI_API_KEY is missing.")

client = genai.Client(api_key=api_key)


def extract_landslide_info(user_message):
    prompt = f"""
    You are an assistant for a Nepal Landslide Monitoring System.

    Extract the following information from the user's message:

    1. location
    2. district
    3. date
    4. severity (High, Medium, Low, or Unknown)
    5. description

    Rules:
    . Never invent missing information.
    . Use null for missing fields.
    . Do not guess the district.
    . Severity must be based on evidence in the report.
    . Return only valid JSON.
    . If any information is missing return null value for that field
    . Do not ask question under the JSON response
    . The application will ask user for the missing information

    User message:
    {user_message}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )
    return json.loads(response.text)


def get_missing_info(data):
    required_field = ["location", "district", "date", "description"]
    missing = []
    for field in required_field:
        if not data.get(field):
            missing.append(field)

    return missing


questions = {
    "location": "Where did the landslide occur? ",
    "district": "In which district landslide occur? ",
    "date": "When did the landslide occur?",
    "description": "Enter quite description "
}


def get_questions(missing):
    ques = []
    for field in missing:
        ques.append(questions[field])
    return ques


def collect_missing_info(data, missing):
    for field in missing:
        answer = input(questions[field])
        data[field] = answer.strip()

    return data


def validate_report(data):
    error = []
    required_field = ["location", "district", "date", "description"]
    for field in required_field:
        if not data.get(field) or not str(data.get(field, "")).strip():
            error.append(f"{field} is missing")

    valid_districts = [
        # Koshi Province
        "Bhojpur", "Dhankuta", "Ilam", "Jhapa", "Khotang",
        "Morang", "Okhaldhunga", "Panchthar", "Sankhuwasabha",
        "Solukhumbu", "Sunsari", "Taplejung", "Terhathum",
        "Udayapur",

        # Madhesh Province
        "Bara", "Dhanusha", "Mahottari", "Parsa", "Rautahat",
        "Saptari", "Sarlahi", "Siraha",

        # Bagmati Province
        "Bhaktapur", "Chitwan", "Dhading", "Dolakha",
        "Kathmandu", "Kavrepalanchok", "Lalitpur",
        "Makwanpur", "Nuwakot", "Ramechhap", "Rasuwa",
        "Sindhuli", "Sindhupalchok",

        # Gandaki Province
        "Baglung", "Gorkha", "Kaski", "Lamjung", "Manang",
        "Mustang", "Myagdi", "Nawalpur", "Parbat",
        "Syangja", "Tanahun",

        # Lumbini Province
        "Arghakhanchi", "Banke", "Bardiya", "Dang",
        "Gulmi", "Kapilvastu", "Parasi", "Palpa",
        "Pyuthan", "Rolpa", "Rukum East", "Rupandehi",

        # Karnali Province
        "Dailekh", "Dolpa", "Humla", "Jajarkot",
        "Jumla", "Kalikot", "Mugu", "Rukum West",
        "Salyan", "Surkhet",

        # Sudurpashchim Province
        "Achham", "Baitadi", "Bajhang", "Bajura",
        "Dadeldhura", "Darchula", "Doti", "Kailali",
        "Kanchanpur"
    ]
    allowed_severity = ["High", "Low", "Medium", "Unknown"]
    if data.get("severity") not in allowed_severity:
        error.append("Invalid severity")

    district = str(data.get("district", "")).strip().title()
    if district not in valid_districts:
        error.append("Enter valid district")

    if not convert_date(data.get("date", "")):
        error.append("Invalid date")

    return error



def convert_date(value):
    value = str(value or "").strip().lower()

    if value == "today":
        return date.today().isoformat()

    elif value == "yesterday":
        return (date.today() - timedelta(days=1)).isoformat()

    formats = [
        "%Y-%m-%d",       # 2014-08-02
        "%Y/%m/%d",       # 2014/08/02
        "%B %d, %Y",      # August 2, 2014
        "%b %d, %Y",      # Aug 2, 2014
        "%d %B %Y",       # 2 August 2014
        "%d %b %Y"        # 2 Aug 2014
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue

    return None

