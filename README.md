<div align="center">

# 🎓 VisionVoice AI
### Smart Attendance Management System using Face & Voice Recognition

**A Streamlit-based attendance platform for teachers and students, powered by biometric recognition and Supabase.**

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.58.0-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![InsightFace](https://img.shields.io/badge/Face%20Recognition-InsightFace-blue)](https://github.com/deepinsight/insightface)
[![Supabase](https://img.shields.io/badge/Database-Supabase-3ECF8E?logo=supabase&logoColor=white)](https://supabase.com/)

**[🚀 Live Demo](https://visionvoice-ai-main.streamlit.app/)** · **[📁 Source Code](https://github.com/Ishu335/AI-Attendence)**

</div>

---

## 📖 Overview

**VisionVoice AI** is an AI-powered attendance management application that helps teachers organize classes and take attendance using facial recognition or voice recognition. Students can create biometric profiles, join subjects through shared codes or QR links, and review their attendance records.

The project combines **InsightFace + ONNX Runtime** for facial embeddings, **Resemblyzer** for speaker embeddings, **Streamlit** for the interface, and **Supabase** for persistence.

## ✨ Features

| 👨‍🏫 Teacher portal | 👩‍🎓 Student portal |
| --- | --- |
| Register and sign in with a password | Register with a face image and optionally a voice sample |
| Create and manage subjects and sections | Sign in using face recognition |
| Share subject enrollment links and QR codes | Enroll in subjects using a code or shared link |
| Upload multiple classroom photos for face-based attendance | Review enrolled subjects and attendance counts |
| Run voice-based attendance | Unenroll from subjects |
| Review attendance records and per-session summaries | Track attended and total sessions |

### 🧠 AI recognition

- **Face recognition:** InsightFace `buffalo_l` (using ONNX Runtime CPU execution) detects faces and extracts embeddings. The attendance pipeline uses a linear SVM for candidate classification and cosine-similarity matching for verification.
- **Voice recognition:** Resemblyzer generates speaker embeddings from recorded audio. The application supports speaker matching and processing longer audio into speech segments for attendance.
- **Attendance logging:** Attendance results are associated with subjects and stored in Supabase, where dashboards can retrieve them.

> **Note:** Biometric recognition can produce false matches or missed detections. Verify attendance results before relying on them. This project is a demonstration, not a certified identity-verification system.

## 🖼️ Project screenshots

The following images are stored in this repository:

<div align="center">
  <img src="screen_short/Screenshot%202026-06-23%20200437.png" width="85%" alt="VisionVoice AI application screenshot 1" />
  <br/><br/>
  <img src="screen_short/Screenshot%202026-06-23%20200535.png" width="85%" alt="VisionVoice AI application screenshot 2" />
  <br/><br/>
  <img src="screen_short/Screenshot%202026-06-23%20200601.png" width="85%" alt="VisionVoice AI application screenshot 3" />
</div>

## 🛠️ Tech stack

| Layer | Technologies |
| --- | --- |
| UI / application | Python, Streamlit 1.58.0 |
| Image processing | OpenCV (headless), Pillow, NumPy |
| Face recognition | InsightFace 0.7.3, ONNX, ONNX Runtime, scikit-learn |
| Voice recognition | Resemblyzer, Librosa, SoundFile, WebRTC VAD |
| Data handling | Pandas, SciPy |
| Database | Supabase |
| Authentication | bcrypt for teacher password hashing |
| Class sharing | Segno (QR-code generation) |
| Containerization | Docker, Docker Compose |

Exact Python dependency versions are listed in [`requirements.txt`](requirements.txt).

## 📂 Project structure

```text
AI-Attendence/
├── app.py                      # Streamlit entry point and portal routing
├── src/
│   ├── screens/                # Home, teacher, student, and dashboard screens
│   ├── components/             # Enrollment, attendance, subject and QR dialogs
│   ├── pipline/                # Face and voice recognition pipelines
│   │   ├── face_pipeline.py
│   │   └── voice_pipeline.py
│   ├── database/               # Supabase client and database operations
│   │   ├── db.py
│   │   └── instance_db.py
│   └── ui/                     # Layout and registration styles
├── img/                        # Application image assets
├── screen_short/               # Project screenshots
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

> `pipline/` and `screen_short/` are the directory names currently used by the project.

## 🚀 Getting started

### Prerequisites

- **Python 3.11** (the version used by this project's Docker image)
- Git and pip
- A Supabase project with the application's required tables and access permissions
- Camera and/or microphone permissions for biometric enrollment and sign-in
- Network connectivity for Supabase access

### 1. Clone the repository

```bash
git clone https://github.com/Ishu335/AI-Attendence.git
cd AI-Attendence
```

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> Some face/voice dependencies may require operating-system build tools. Initial InsightFace model loading may download model files. Allow time and disk space for the models.

### 4. Configure Streamlit secrets

Create `.streamlit/secrets.toml` in the project root:

```toml
SUPABASE_URL = "https://your-project.supabase.co"
SUPABASE_KEY = "your-supabase-client-key"
DOMAIN_URL = "http://localhost:8501/"
```

The application reads these exact names from `st.secrets` (`src/database/instance_db.py` and `src/components/share_subject_dialog.py`). For a hosted deployment, set `DOMAIN_URL` to the hosted app URL and configure secrets in the hosting platform.

**Never commit `.streamlit/secrets.toml` or real credentials.** Do not use a privileged Supabase service-role key in a publicly accessible app; configure least-privilege credentials and appropriate Row Level Security policies. Ensure the project database schema exists before running the application.

### 5. Run the application

```bash
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

## 🐳 Run with Docker

The repository includes a `Dockerfile` based on `python:3.11-slim` and a `docker-compose.yml` exposing port `8501`.

```bash
docker compose up --build
```

Visit **http://localhost:8501**.

> Configure your Streamlit secrets before launching. The existing Compose configuration mounts the project directory into the container. Keep credentials out of source control and avoid publishing secrets in container images.

## 🔄 How it works

**Teacher workflow**

1. Register or log in through the Teacher Portal.
2. Create a subject and share its join code or QR link.
3. Select a subject, upload classroom photos, and run face analysis **or** choose voice attendance.
4. Review attendance results and inspect saved attendance records.

**Student workflow**

1. Open the Student Portal and capture a face photo.
2. If unrecognized, register a new profile and optionally record a voice sample.
3. Join a subject using its enrollment code or teacher-provided link.
4. View enrolled subjects and attendance totals in the student dashboard.

## 🔐 Privacy and limitations

This application processes **face and optionally voice embeddings**, which are sensitive biometric data. Use it only with informed participant consent. Protect access to the Supabase database, limit retention, and establish an appropriate deletion procedure before using real student data. The repository does not establish production-grade anti-spoofing, compliance, or accuracy guarantees.

The application also requires an existing Supabase schema; database creation SQL and automated provisioning instructions are not included in this README.

## 🤝 Contributing

Contributions are welcome. Fork the repository, create a feature branch, make your change, and open a pull request with a description and any relevant tests or screenshots.

## 👨‍💻 Author

**[Ishu335](https://github.com/Ishu335)**  
Project repository: [AI-Attendence](https://github.com/Ishu335/AI-Attendence)

---

<div align="center"><strong>VisionVoice AI — Smarter attendance with computer vision and speaker recognition.</strong></div>
