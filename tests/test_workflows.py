import os
import sys
import types
import unittest
from io import BytesIO
from unittest.mock import Mock, patch

from PIL import Image
from postgrest.exceptions import APIError
import streamlit as st
from streamlit.testing.v1 import AppTest


os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
database = types.ModuleType("src.database.instance_db")
database.supabase = Mock()
sys.modules[database.__name__] = database
try:
    from src.components import attendace_result_dialog, auto_enroll_dialog, tacher_tab
    from src.components import dialog_voice_attendance, subject_dialog
    from src.database import db
    from src.pipline.face_pipeline import match_face
    from src.screens import student, student_dashboard, teacher, teacher_dashboard
finally:
    del sys.modules[database.__name__]


def app_test():
    return AppTest.from_file("app.py", default_timeout=30)


def button(app, label):
    return next(item for item in app.button if item.label == label)


class WorkflowTests(unittest.TestCase):
    def teacher_app(self):
        app = app_test()
        app.session_state["login_state"] = "teacher"
        app.session_state["teacher_data"] = {"teacher_id": 1}
        return app

    def test_home(self):
        self.assertFalse(app_test().run().exception)

    def test_home_portal_buttons_open_their_sign_in_screens(self):
        for label, role in (("Teacher Portal", "teacher"), ("Student Portal", "student")):
            with self.subTest(role=role):
                app = app_test().run()
                button(app, label).click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["login_state"], role)

    @patch.object(teacher_dashboard, "get_teacher_subject", return_value=[])
    @patch.object(teacher, "teacher_login", side_effect=[None, {"teacher_id": 1, "name": "Sam"}])
    def test_teacher_sign_in_explains_invalid_credentials_and_opens_dashboard(self, login, _):
        app = app_test().run()
        button(app, "Teacher Portal").click().run()
        app.text_input[0].set_value("sam")
        app.text_input[1].set_value("wrong")
        button(app, "Sign in").click().run()
        self.assertIn("incorrect", app.error[0].value)
        app.text_input[1].set_value("correct")
        button(app, "Sign in").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(button(app, "Create your first subject"))
        login.assert_called_with("sam", "correct")

    @patch.object(teacher_dashboard, "get_teacher_subject", return_value=[])
    def test_teacher_with_no_subjects(self, get_subjects):
        app = self.teacher_app().run()
        self.assertFalse(app.exception)
        self.assertIn("haven't created any subject", app.warning[0].value)

    @patch.object(teacher_dashboard, "get_teacher_subject", return_value=[{
        "subject_id": 2, "name": "Math", "section": "A", "subject_code": "MATH",
        "total_students": 2, "total_classes": 1,
    }])
    @patch.object(tacher_tab, "get_attendance_for_teacher", return_value=[])
    def test_teacher_dashboard_navigation(self, get_attendance, get_subjects):
        app = self.teacher_app().run()
        self.assertFalse(app.exception)
        get_subjects.assert_called_once_with(1)
        button(app, "Manage Subjects").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(button(app, "Share enrollment link"))
        button(app, "Attendance Records").click().run()
        self.assertFalse(app.exception)
        get_attendance.assert_called_once_with(1)

    @patch.object(student_dashboard, "get_student_subjects", return_value=[{"subjects": {
        "subject_id": 2, "name": "Math", "section": "A", "subject_code": "MATH",
    }}])
    @patch.object(student_dashboard, "get_student_attendance", return_value=[
        {"subject_id": 2, "subjects": {"name": "Math"}, "is_present": False, "timestamp": "2026-12-06T08:00:00Z"},
        {"subject_id": 2, "subjects": {"name": "Math"}, "is_present": True, "timestamp": "2026-12-07T08:00:00Z"},
    ])
    def test_student_dashboard_shows_subject_and_latest_attendance_first(self, *_):
        app = app_test()
        app.session_state["login_state"] = "student"
        app.session_state["student_data"] = {"student_id": 8, "name": "Sam"}
        app.run()
        self.assertFalse(app.exception)
        self.assertTrue(button(app, "Unenroll This Course"))
        self.assertEqual(app.dataframe[0].value["Status"].tolist(), ["Present", "Absent"])

    @patch.object(attendace_result_dialog, "create_attendance")
    @patch.object(tacher_tab, "check_face")
    @patch.object(teacher_dashboard, "get_teacher_subject")
    def test_face_review_survives_rerun_and_failed_save(self, get_subjects, check_face, save):
        get_subjects.return_value = [{
            "subject_id": 2, "name": "Math", "section": "A", "subject_code": "MATH",
            "total_students": 1, "total_classes": 0,
        }]
        check_face.return_value = [types.SimpleNamespace(embedding=[1, 0])]
        roster = Mock()
        roster.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [
            {"students": {"student_id": 8, "name": "Sam", "face_embedding": [1, 0]}}
        ]
        app = self.teacher_app()
        app.session_state["attendance_images"] = [Image.new("RGB", (16, 16))]
        with patch.object(tacher_tab, "supabase", roster):
            app.run()
            button(app, "Run Face Analysis").click().run()
            self.assertFalse(app.exception)
            check_face.assert_called_once()
            session_id = app.session_state["pending_attendance"][1]
            save.side_effect = [RuntimeError("offline"), None]
            button(app, "Confirm and Save").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(app.error)
            self.assertEqual(app.session_state["pending_attendance"][1], session_id)
            button(app, "Confirm and Save").click().run()
            self.assertFalse(app.exception)
            self.assertIsNone(app.session_state.filtered_state.get("pending_attendance"))
            self.assertEqual(app.session_state["attendance_images"], [])
            self.assertEqual(save.call_args_list[0], save.call_args_list[1])
            self.assertEqual(save.call_args.args[0][0]["session_id"], session_id)
            self.assertTrue(save.call_args.args[0][0]["is_present"])

    def test_unsigned_student_does_not_open_qr_dialog(self):
        app = app_test()
        app.query_params["join-code"] = "MATH"
        with patch.object(auto_enroll_dialog, "find_join_subject") as lookup:
            app.run()
        self.assertFalse(app.exception)
        lookup.assert_not_called()

    @patch.object(student_dashboard, "get_student_attendance", return_value=[])
    @patch.object(student_dashboard, "get_student_subjects", return_value=[])
    @patch.object(auto_enroll_dialog, "get_student_subjects", return_value=[])
    @patch.object(auto_enroll_dialog, "enroll_student_to_subject")
    def test_signed_in_student_can_accept_qr(self, enroll, *_):
        app = app_test()
        app.query_params["join-code"] = "MATH"
        app.session_state["student_data"] = {"student_id": 8}
        with patch.object(auto_enroll_dialog, "find_join_subject", return_value={"subject_id": 2, "name": "Math"}):
            app.run()
            self.assertFalse(app.exception)
            button(app, "Yes").click().run()
        self.assertFalse(app.exception)
        enroll.assert_called_once_with(8, 2)
        self.assertNotIn("join-code", app.query_params)

    @patch.object(student_dashboard, "get_student_attendance", return_value=[])
    @patch.object(student_dashboard, "get_student_subjects", return_value=[])
    def test_unknown_qr_code_can_be_closed(self, *_):
        app = app_test()
        app.query_params["join-code"] = "UNKNOWN"
        app.session_state["student_data"] = {"student_id": 8}
        with patch.object(auto_enroll_dialog, "find_join_subject", return_value=None):
            app.run()
            self.assertFalse(app.exception)
            self.assertIn("not found", app.error[0].value)
            button(app, "Close").click().run()
        self.assertFalse(app.exception)
        self.assertNotIn("join-code", app.query_params)

    @patch.object(student_dashboard, "get_student_attendance", return_value=[])
    @patch.object(student_dashboard, "get_student_subjects", return_value=[])
    def test_qr_continues_after_student_sign_in(self, *_):
        app = app_test()
        app.query_params["join-code"] = "MATH"
        photo = BytesIO()
        Image.new("RGB", (16, 16)).save(photo, format="PNG")
        with (
            patch.object(st, "camera_input", return_value=photo),
            patch.object(student, "check_face", return_value=[types.SimpleNamespace(embedding=[1, 0])]),
            patch.object(student, "get_face_candidates", return_value={8: [1, 0]}),
            patch.object(student, "get_student_profile", return_value={"student_id": 8, "name": "Sam"}) as profile,
            patch.object(auto_enroll_dialog, "find_join_subject", return_value=None) as lookup,
        ):
            app.run()
            self.assertFalse(app.exception)
            profile.assert_called_once_with(8)
            self.assertFalse(app.text_input)
            lookup.assert_called_once_with("MATH")

    @patch.object(student_dashboard, "get_student_attendance", return_value=[])
    @patch.object(student_dashboard, "get_student_subjects", return_value=[])
    def test_new_student_can_create_profile_without_voice(self, *_):
        app = app_test()
        app.session_state["login_state"] = "student"
        photo = BytesIO()
        Image.new("RGB", (16, 16)).save(photo, format="PNG")
        face = types.SimpleNamespace(embedding=student.np.array([1, 0]))
        with (
            patch.object(st, "camera_input", return_value=photo),
            patch.object(student, "check_face", return_value=[face]),
            patch.object(student, "get_face_candidates", return_value={}),
            patch.object(student, "create_student", return_value=[{"student_id": 8, "name": "Sam"}]) as create,
        ):
            app.run()
            app.text_input[0].set_value("Sam")
            button(app, "Create profile").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["student_data"]["student_id"], 8)
            create.assert_called_once_with("Sam", face_embedding=[1, 0], voice_embedding=None)

    def test_voice_processing_failure_has_no_attendance_to_save(self):
        app = AppTest.from_string("""
from src.components.dialog_voice_attendance import voice_attendance_dialog
voice_attendance_dialog(2)
""", default_timeout=30)
        roster = Mock()
        roster.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [
            {"students": {"student_id": 8, "name": "Sam", "voice_embedding": [1, 0]}}
        ]
        app.run()
        self.assertTrue(button(app, "Analyze Audio").disabled)
        with (
            patch.object(st, "audio_input", return_value=BytesIO(b"bad audio")),
            patch.object(dialog_voice_attendance, "supabase", roster),
            patch.object(dialog_voice_attendance, "process_bulk_audio", side_effect=ValueError),
        ):
            app.run()
            button(app, "Analyze Audio").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertIsNone(app.session_state.filtered_state.get("pending_attendance"))

    def test_voice_review_requires_manual_status_for_unmatched_students(self):
        app = AppTest.from_string("""
import streamlit as st
from src.components.attendace_result_dialog import attendace_result_dialog
from src.components.dialog_voice_attendance import voice_attendance_dialog

if st.session_state.get("pending_attendance"):
    attendace_result_dialog()
else:
    voice_attendance_dialog(2)
""", default_timeout=30)
        roster = Mock()
        roster.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [
            {"students": {"student_id": 8, "name": "Sam", "voice_embedding": [1, 0]}},
            {"students": {"student_id": 9, "name": "Lee", "voice_embedding": None}},
        ]
        with (
            patch.object(st, "audio_input", return_value=BytesIO(b"audio")),
            patch.object(dialog_voice_attendance, "supabase", roster),
            patch.object(dialog_voice_attendance, "process_bulk_audio", return_value={8: 0.9}),
            patch.object(attendace_result_dialog, "create_attendance") as save,
        ):
            app.run()
            button(app, "Analyze Audio").click().run()
            self.assertFalse(app.exception)
            subject_id, session_id, _, _ = app.session_state["pending_attendance"]
            self.assertEqual(subject_id, 2)
            button(app, "Confirm and Save").click().run()
            self.assertIn("Set a status", app.warning[0].value)
            save.assert_not_called()
            app.session_state[f"attendance_review_{session_id}"] = {
                "edited_rows": {1: {"Status": "Absent"}}, "added_rows": [], "deleted_rows": []
            }
            button(app, "Confirm and Save").click().run()
            self.assertFalse(app.exception)
            save.assert_called_once()
            self.assertEqual([log["is_present"] for log in save.call_args.args[0]], [True, False])

    def test_new_student_profile_does_not_write_password(self):
        with patch.object(db, "supabase") as supabase:
            db.create_student("Sam", face_embedding=[1, 0])
        supabase.table.return_value.insert.assert_called_once_with({
            "name": "Sam", "face_embedding": [1, 0], "voice_embedding": None,
        })

    def test_teacher_subjects_load_without_session_column(self):
        with patch.object(subject_dialog, "supabase") as supabase:
            table = supabase.table.return_value
            table.select.return_value.eq.return_value.execute.side_effect = [
                APIError({"message": "column attendance_logs_1.session_id does not exist", "code": "42703"}),
                types.SimpleNamespace(data=[{
                    "subject_id": 2, "subject_students": [{"count": 2}],
                    "attendance_logs": [{"timestamp": "a"}, {"timestamp": "a"}, {"timestamp": "b"}],
                }]),
            ]
            self.assertEqual(subject_dialog.get_teacher_subject(1), [{
                "subject_id": 2, "total_students": 2, "total_classes": 2,
            }])
        table.select.assert_called_with("*, subject_students(count), attendance_logs(timestamp)")

    def test_legacy_attendance_save_skips_students_already_saved(self):
        logs = [
            {"session_id": "uuid", "subject_id": 2, "student_id": 8, "timestamp": "time", "is_present": True},
            {"session_id": "uuid", "subject_id": 2, "student_id": 9, "timestamp": "time", "is_present": False},
        ]
        with patch.object(db, "supabase") as supabase:
            table = supabase.table.return_value
            table.upsert.return_value.execute.side_effect = APIError({
                "message": "Could not find the 'session_id' column of 'attendance_logs' in the schema cache",
                "code": "PGRST204",
            })
            table.select.return_value.eq.return_value.eq.return_value.execute.return_value.data = [{"student_id": 8}]
            db.create_attendance(logs)
        table.insert.assert_called_once_with([
            {"subject_id": 2, "student_id": 9, "timestamp": "time", "is_present": False},
        ])

    def test_face_match_checks_only_supplied_candidates(self):
        self.assertEqual(match_face([1, 0], {5: [0, 1], 8: [1, 0]}), 8)
        self.assertIsNone(match_face([1, 0], {5: [0, 1], 6: [0, 0]}))


if __name__ == "__main__":
    unittest.main()
