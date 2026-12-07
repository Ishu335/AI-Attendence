from  src.database.instance_db import supabase
import bcrypt
from postgrest.exceptions import APIError
import streamlit as st #type:ignore

def hass_password(password):
    return bcrypt.hashpw( password.encode(),bcrypt.gensalt()).decode()

def check_password(password,hased_password):
    return bcrypt.checkpw(password.encode(),hased_password.encode())

def check_teacher_username(username):
    responce=supabase.table('teachers').select("username").eq("username",username).execute()
    return len(responce.data)>0

def teacher_register(username,password,name):
    data={
        'username':username,
        'password':hass_password(password),
        'name':name
    }
    response=supabase.table("teachers").insert(data).execute()
    return response.data

def teacher_login(username,password):
    if not 0 < len(password.encode("utf-8")) <= 72:
        return None
    response=supabase.table('teachers').select('teacher_id,name,password').eq('username',username).execute()
    if response.data:
        teacher=response.data[0]
        if check_password(password,teacher.pop('password')):
            return teacher
    return None

def get_face_candidates():
    response = supabase.table("students").select("student_id,face_embedding").execute()
    return {row["student_id"]: row["face_embedding"] for row in response.data if row["face_embedding"]}

def get_student_profile(student_id):
    response = (supabase.table("students").select("student_id,name")
                .eq("student_id", student_id).execute())
    return response.data[0] if response.data else None

def valid_password_length(password):
    return 8 <= len(password.encode("utf-8")) <= 72

def create_student(new_name, face_embedding=None, voice_embedding=None):
    data={
        'name':new_name,
        'face_embedding':face_embedding,
        'voice_embedding':voice_embedding
    }
    response=supabase.table("students").insert(data).execute()
    return response.data


def create_subject(sub_code,sub_name,section,teacher_id):
    data={
        "subject_code":sub_code,
            "name":sub_name,
            "section":section,
            "teacher_id":teacher_id
    }
    response=supabase.table("subjects").insert(data).execute()
    return response.data

def find_join_subject(subject_code):
    response = (supabase.table("subjects").select("subject_id,name")
                .eq("subject_code", subject_code.strip().upper()).limit(2).execute())
    return response.data[0] if len(response.data) == 1 else None

def enroll_student_to_subject(student_id,subject_id):
    data={'student_id':student_id,
        'subject_id':subject_id}
    responce=supabase.table('subject_students').upsert(
        data, on_conflict="subject_id,student_id", ignore_duplicates=True
    ).execute()
    get_student_subjects.clear(student_id)
    return responce.data

def unenroll_student_to_subject(student_id,subject_id):
    responce=supabase.table('subject_students').delete().eq('student_id',student_id).eq('subject_id',subject_id).execute()
    get_student_subjects.clear(student_id)
    return responce.data

@st.cache_data(ttl=30)
def get_student_subjects(student_id):
    responce=supabase.table('subject_students').select('*,subjects(*)').eq('student_id',student_id).execute()
    return responce.data


def get_student_attendance(student_id):
    responce=supabase.table('attendance_logs').select('*,subjects(*)').eq('student_id',student_id).execute()
    # st.write(responce.data)
    return responce.data


def missing_attendance_session_column(error):
    return error.code in {"42703", "PGRST204"} and "session_id" in (error.message or "")


def create_attendance(logs):
    if not logs:
        return []

    table = supabase.table("attendance_logs")
    try:
        return table.upsert(
            logs, on_conflict="session_id,student_id", ignore_duplicates=True
        ).execute().data
    except APIError as error:
        if not missing_attendance_session_column(error):
            raise

    # A review uses one subject and timestamp for the entire batch, including retries.
    session = logs[0]
    existing = (table.select("student_id").eq("subject_id", session["subject_id"])
                .eq("timestamp", session["timestamp"]).execute().data)
    saved_ids = {row["student_id"] for row in existing}
    pending = [
        {key: value for key, value in log.items() if key != "session_id"}
        for log in logs if log["student_id"] not in saved_ids
    ]
    return table.insert(pending).execute().data if pending else []

def get_attendance_for_teacher(teacher_id):
    responce=supabase.table('attendance_logs').select("*,subjects!inner(*)").eq('subjects.teacher_id',teacher_id).execute()
    return responce.data
