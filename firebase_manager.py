

import pyrebase

import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv("key.env")


def get_secret(name):
    value = os.getenv(name)
    if value:
        return value

    try:
        return st.secrets[name]
    except Exception:
        return None


firebaseConfig = {

    'apiKey': get_secret("FIREBASE_API_KEY"),
    'authDomain': "landslide-project-6bec7.firebaseapp.com",
    'databaseURL': "https://landslide-project-6bec7-default-rtdb.firebaseio.com",
    'projectId': "landslide-project-6bec7",
    'storageBucket': "landslide-project-6bec7.firebasestorage.app",
    'messagingSenderId': "49181180419",
    'appId': "1:49181180419:web:79a72a54943bfab64d4436",
    'measurementId': "G-DJH83KX5T0"

}

if not firebaseConfig['apiKey']:
    raise ValueError("FIREBASE_API_KEY is missing.")

firebase = pyrebase.initialize_app(firebaseConfig)
db = firebase.database()
auth = firebase.auth()


def read_data():

    raw = db.child("landslides").get().val()
    if not isinstance(raw, dict):
        return {}
    # Filter out non-report entries such as 'admins' UID strings
    return {k: v for k, v in raw.items() if isinstance(v, dict)}



def create_data(report_id, report):
    db.child("landslides").child(report_id).set(report)


def admin_login(email, password):
    user = auth.sign_in_with_email_and_password(email, password)

    uid = user["localId"]
    token = user["idToken"]

    is_admin = db.child("admins").child(uid).get(token).val()

    if is_admin is not True:
        raise ValueError("You are not authorized as an admin.")

    return user


def update_status(report_id, status, token):
    db.child("landslides").child(report_id).update({
        "status": status
    }, token)
