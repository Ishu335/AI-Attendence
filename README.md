# VisionVoice Attendance

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.58.0-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![InsightFace](https://img.shields.io/badge/Face%20Recognition-InsightFace-blue)](https://github.com/deepinsight/insightface)
[![Supabase](https://img.shields.io/badge/Database-Supabase-3ECF8E?logo=supabase&logoColor=white)](https://supabase.com/)
Classroom attendance from photos and recorded roll calls, with teacher review before records are saved. Teachers manage subjects and enrollment. Students sign in by face and see their attendance in a separate dashboard.

[Live demo](https://visionvoice-ai-main.streamlit.app/) · [Source repository](https://github.com/Ishu335/AI-Attendence)

**Topics** `python` · `streamlit` · `supabase` · `docker` · `attendance-management` · `face-recognition` · `speaker-recognition` · `qr-code`

[Getting started](#getting-started) · [How it works](#how-it-works) · [Teacher workflow](#teacher-workflow) · [Student workflow](#student-workflow) · [Project structure](#project-structure) · [Testing](#testing)

## Getting started

You’ll need a Supabase project and either Python 3.11 or Docker with Compose. Use a webcam for student face sign-in and a microphone for optional voice enrollment and voice attendance.

1. Run [`supabase/schema.sql`](supabase/schema.sql) in the Supabase SQL Editor. Back up an existing database first. If duplicate subject codes or memberships prevent the unique indexes from being created, resolve those duplicates and run the script again.
2. Create `.streamlit/secrets.toml` in the project folder.

   ```toml
   SUPABASE_URL = "https://your-project.supabase.co"
   SUPABASE_KEY = "your-server-only-supabase-secret-or-service-role-key"
   DOMAIN_URL = "http://localhost:8501"
   TEACHER_REGISTRATION_CODE = "a-long-random-code-for-approved-teachers"
   ```

   Keep the Supabase key and registration code in server-side secrets. The schema restricts direct table access to the backend service role. Share the registration code only with approved teachers. Teacher account creation is disabled if no code is configured. For QR enrollment from other devices, set `DOMAIN_URL` to the address students use to open the app.

### Run locally

On Windows, use PowerShell from the project folder.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux, use `python3.11 -m venv .venv` and replace the Windows Python executable in the last two commands with `./.venv/bin/python`.

### Run with Docker

Create the same secrets file before starting Compose.

```sh
docker compose up --build
```

Open [VisionVoice locally](http://localhost:8501) after the app starts. Compose mounts the secrets file read-only at runtime. InsightFace may need internet access to download model weights on first use. Check the model weights’ license before deploying.

## How it works

```mermaid
flowchart LR
    A["Classroom photos or recorded roll call"] --> B["Extract face or voice embeddings"]
    R["Stored embeddings for the subject roster"] --> C["Match enrolled students"]
    B --> C
    C --> D["Teacher reviews and edits results"]
    D --> E["Confirm and save attendance"]
    E --> F["Supabase attendance records"]
    F --> G["Teacher and student dashboards"]
```

1. **Enrollment.** A student takes a photo to sign in or create a profile. InsightFace converts the face into a numerical representation called an embedding. A profile may also include a voice embedding. Joining with a subject code or QR link associates that profile with the subject roster.
2. **Recognition.** For photos, InsightFace detects faces and the app compares their embeddings to the roster using cosine similarity. For audio, librosa separates the recording into segments and Resemblyzer extracts speaker embeddings to compare with enrolled voice profiles.
3. **Review and save.** VisionVoice opens an editable attendance review. A teacher can correct individual statuses before confirming. Confirmed records are written to Supabase and appear on the dashboards.

| Layer | Technology | Role |
| --- | --- | --- |
| Interface | Streamlit | Role-based dashboards, camera and audio input, and attendance review |
| Face recognition | InsightFace, ONNX Runtime, NumPy | Face detection, embeddings, and similarity scoring |
| Voice recognition | librosa, Resemblyzer | Audio preprocessing and speaker embeddings |
| Data and enrollment | Supabase PostgreSQL, Segno | Profiles, subjects, enrollment, attendance logs, and QR codes |
| Deployment | Docker Compose | Containerized app with a runtime secrets mount |

## Teacher workflow

1. Open **Teacher Portal** and sign in with your username and password. Use **Create a teacher account** if you have an administrator’s registration code.
2. Select **Create your first subject** on an empty dashboard, or open **Manage Subjects** to create another subject. Enter a name, unique subject code, and section.
3. Select **Share enrollment link** to show the link and QR code. Students can also enroll using the subject code.
4. Open **Take Attendance** and select the subject. Choose **Add classroom photos** to capture or upload images, then select **Run Face Analysis**. For roll call, select **Record voice attendance** and have students respond one at a time.
5. Review and correct student statuses, then select **Confirm and Save**. Past sessions appear under **Attendance Records**.

## Student workflow

1. Open **Student Portal** or a teacher’s QR link. Allow camera access, face the camera in good light, and take a photo. Student sign-in uses face recognition without a password.
2. If you are new, choose **Create profile**. A voice sample is optional and enables voice attendance. If you already have a profile and the app can’t match your face, retake the photo.
3. Confirm the enrollment prompt after opening a QR link, or select **Enroll in Subject** and enter the code. Your dashboard shows sessions attended, subject progress, and recent records.

To switch between the cream light theme and dark mode, open **⋮ → Settings → Theme**.

## Project structure

```text
.
├── app.py                  # Streamlit entry point and portal routing
├── .streamlit/
│   └── config.toml         # Light and dark theme configuration
├── src/
│   ├── screens/            # Home, sign-in, and role-based dashboards
│   ├── components/         # Subject, enrollment, capture, and review UI
│   ├── database/           # Supabase client and data operations
│   ├── pipline/            # Face and voice recognition pipelines
│   └── ui/                 # Shared layouts and CSS
├── img/                    # Logo and portal illustrations
├── screen_short/           # Screenshots from an earlier interface
├── supabase/
│   └── schema.sql          # Tables, indexes, and access controls
├── tests/
│   └── test_workflows.py    # Workflow and regression tests
├── requirements.txt       # Python dependencies
├── Dockerfile              # Container build
└── docker-compose.yml      # Local container service and secrets mount
```

## Database compatibility

Existing databases without `attendance_logs.session_id` can load and save attendance using the subject and timestamp. Apply the schema update to enable UUID-based sessions and database-level duplicate protection.

## Testing

Run the workflow tests from the project folder using the Python environment where you installed the dependencies.

```sh
python -m unittest discover -s tests -v
docker compose config --quiet
```

The tests use mocked database operations and recognition inputs where needed. Check face and voice accuracy in your classroom before relying on automated suggestions for official attendance.

## Screenshots

These repository screenshots show an earlier version of the interface.

- [Screenshot 1](screen_short/Screenshot%202026-06-23%20200437.png)
- [Screenshot 2](screen_short/Screenshot%202026-06-23%20200535.png)
- [Screenshot 3](screen_short/Screenshot%202026-06-23%20200601.png)

## Biometric data

VisionVoice stores face embeddings and optional voice embeddings in Supabase. Obtain informed consent, restrict database access, and establish retention and deletion procedures before using real student data. Review model suggestions before recording attendance. Face sign-in has no liveness check.

## Contributing

Fork the repository, create a feature branch, and open a pull request describing the changes and the tests you ran.

Project maintained by [Ishu335](https://github.com/Ishu335).
