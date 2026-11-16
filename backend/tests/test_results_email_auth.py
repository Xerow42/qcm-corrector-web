import ast
import unittest
from pathlib import Path
from unittest.mock import Mock

from fastapi import APIRouter, Body, FastAPI, HTTPException, Query
from fastapi.testclient import TestClient


class ResultsEmailAuthorizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source_path = Path(__file__).resolve().parents[1] / "api" / "routes.py"
        source = source_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        names = {
            "_is_teacher_viewer",
            "_assert_teacher_can_access_session",
            "send_session_results_email",
        }
        selected = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names]
        if len(selected) != len(names):
            raise AssertionError("Required authorization functions were not found")

        cls.namespace = {
            "router": APIRouter(),
            "Query": Query,
            "Body": Body,
            "HTTPException": HTTPException,
        }
        executable = ast.Module(body=selected, type_ignores=[])
        ast.fix_missing_locations(executable)
        exec(compile(executable, str(source_path), "exec"), cls.namespace)
        app = FastAPI()
        app.include_router(cls.namespace["router"])
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def setUp(self):
        self.send = Mock(side_effect=AssertionError("A real e-mail must never be sent by this test"))
        self.db_fetch = Mock(return_value={
            "id_session": 12,
            "id_qcm": 34,
            "id_enseignant": 7,
            "id_createur": 7,
            "id_matiere_enseignant": 7,
        })
        self.namespace.update({
            "_fetch_session_context": self.db_fetch,
            "_fetch_qcm_detail": Mock(return_value={}),
            "_reconcile_pending_student_associations": Mock(return_value=0),
            "_fetch_session_results": Mock(return_value=[]),
            "_smtp_settings": Mock(return_value={"host": ""}),
            "_send_result_email": self.send,
            "_set_session_email_status": Mock(),
        })

    def set_viewer(self, viewer):
        self.namespace["_resolve_viewer"] = Mock(return_value=viewer)

    def test_anonymous_is_rejected_before_db(self):
        self.set_viewer(None)
        response = self.client.post("/api/sessions/12/send-results-email", json={"dry_run": False})
        self.assertEqual(response.status_code, 401)
        self.db_fetch.assert_not_called()
        self.send.assert_not_called()

    def test_other_role_is_forbidden_before_db(self):
        self.set_viewer({"id": 99, "role": "etudiant"})
        response = self.client.post("/api/sessions/12/send-results-email", json={"dry_run": False})
        self.assertEqual(response.status_code, 403)
        self.db_fetch.assert_not_called()
        self.send.assert_not_called()

    def test_unassigned_teacher_is_forbidden(self):
        self.set_viewer({"id": 8, "role": "enseignant"})
        response = self.client.post("/api/sessions/12/send-results-email", json={"dry_run": False})
        self.assertEqual(response.status_code, 403)
        self.send.assert_not_called()

    def test_assigned_teacher_can_preview_without_email(self):
        self.set_viewer({"id": 7, "role": "enseignant"})
        response = self.client.post("/api/sessions/12/send-results-email", json={"dry_run": True})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "preview")
        self.send.assert_not_called()
        self.namespace["_set_session_email_status"].assert_not_called()


if __name__ == "__main__":
    unittest.main()
