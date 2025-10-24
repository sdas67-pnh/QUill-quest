import streamlit as st
import pandas as pd
from pydrive.auth import GoogleAuth
from pydrive.drive import GoogleDrive
from tempfile import NamedTemporaryFile
import os

st.set_page_config(page_title="Student Essay Submission", layout="wide")

# Step 1: Load student Excel with refresh support
@st.cache_data(ttl=300)  # refresh every 5 minutes
def load_students(file_path="students_list.xlsx.xlsx"):
    df = pd.read_excel(file_path)
    df["Team Lead Roll Number"] = df["Team Lead Roll Number"].astype(str)
    return df

students_df = load_students()

def refresh_student_data():
    st.cache_data.clear()
    st.experimental_rerun()

# Step 2: Google Drive authentication
@st.cache_resource
def authenticate_drive():
    gauth = GoogleAuth()
    gauth.LoadCredentialsFile("credentials.json")
    if gauth.credentials is None:
        gauth.settings['port'] = 8501
        gauth.settings['redirect_uri'] = 'http://localhost:8501/'
        gauth.LocalWebserverAuth()
    elif gauth.access_token_expired:
        gauth.Refresh()
    else:
        gauth.Authorize()
    gauth.SaveCredentialsFile("credentials.json")
    return GoogleDrive(gauth)

drive = authenticate_drive()
GOOGLE_DRIVE_FOLDER_ID = "1thdaf9PE5qJgcYGhxRMJix1fxak0t4e_"

def get_student_folder(roll_no):
    folder_name = f"Roll_{roll_no}"
    query = f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents and title='{folder_name}' and mimeType='application/vnd.google-apps.folder'"
    folder_list = drive.ListFile({'q': query}).GetList()
    if folder_list:
        return folder_list[0]['id']
    else:
        folder_metadata = {
            'title': folder_name,
            'parents': [{'id': GOOGLE_DRIVE_FOLDER_ID}],
            'mimeType': 'application/vnd.google-apps.folder'
        }
        folder = drive.CreateFile(folder_metadata)
        folder.Upload()
        return folder['id']

def upload_to_drive(uploaded_file, roll_no, student_name):
    folder_id = get_student_folder(roll_no)
    with NamedTemporaryFile(delete=False, suffix=uploaded_file.name) as tmp:
        tmp.write(uploaded_file.getvalue())
        tmp_path = tmp.name

    drive_file = drive.CreateFile({
        'title': f"{student_name}_{uploaded_file.name}",
        'parents': [{'id': folder_id}]
    })
    drive_file.SetContentFile(tmp_path)
    drive_file.Upload()
    os.unlink(tmp_path)
    return True

# Step 3: UI Section
st.title("📘 Student Essay Submission")

roll_input = st.text_input("Enter your Roll Number")
if st.button("Reload Student List"):
    refresh_student_data()

if roll_input:
    row = students_df[students_df["Team Lead Roll Number"] == roll_input.strip()]
    if not row.empty:
        student_name = row.iloc[0]["Team Lead Name"]
        st.success(f"Welcome, {student_name}! Please upload your essay below.")
        uploaded_file = st.file_uploader(
            "Upload your essay (Word or PDF)", type=["docx", "pdf"])
        if uploaded_file is not None and st.button("Submit Essay"):
            with st.spinner("Uploading to Google Drive..."):
                try:
                    upload_to_drive(uploaded_file, roll_input, student_name)
                    st.success("✅ Essay uploaded successfully!")
                    st.balloons()
                except Exception as e:
                    st.error(f"Upload failed: {str(e)}")
    else:
        st.error("❌ Roll number not found in student list.")
else:
    st.info("Please enter your roll number to start.")
