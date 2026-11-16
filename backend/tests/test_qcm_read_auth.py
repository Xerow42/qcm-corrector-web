import ast
import unittest
from pathlib import Path
from unittest.mock import Mock

from fastapi import APIRouter, HTTPException, Query, FastAPI
from fastapi.testclient import TestClient


class QCMReadAuthorizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source_path = Path(__file__).resolve().parents[1] / "api" / "routes.py"
        source = source_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        required_names = {
            "_is_teacher_viewer",
            "_assert_teacher_can_access_qcm",
            "get_qcm_detail",
        }
        selected = [
            node for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name in required_names
        ]
        found_names = {node.name for node in selected}
        if found_names != required_names:
            raise AssertionError(f"Missing functions: {required_names - found_names}")

        cls.namespace = {
            "router": APIRouter(),
            "HTTPException": HTTPException,
            "Query": Query,
        }
        module = ast.Module(body=selected, type_ignores=[])
        ast.fix_missing_locations(module)
        exec(compile(module, str(source_path), "exec"), cls.namespace)

        app = FastAPI()
        app.include_router(cls.namespace["router"])
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def setUp(self):
        self.fake_qcm = {
            "id": 12,
            "title": "Sample test QCM",
            "teacher": {"id": 7},
        }
        self.fetch = Mock(return_value=self.fake_qcm)
        self.namespace["_fetch_qcm_detail"] = self.fetch

    def set_viewer(self, viewer):
        self.namespace["_resolve_viewer"] = Mock(return_value=viewer)

    def test_anonymous_user_is_rejected_before_database_lookup(self):
        self.set_viewer(None)
        response = self.client.get("/api/qcms/12")
        self.assertEqual(response.status_code, 401)
        self.fetch.assert_not_called()

    def test_unsupported_role_is_forbidden_before_database_lookup(self):
        self.set_viewer({"id": 99, "role": "etudiant"})
        response = self.client.get("/api/qcms/12")
        self.assertEqual(response.status_code, 403)
        self.fetch.assert_not_called()

    def test_other_teacher_cannot_read_the_qcm(self):
        self.set_viewer({"id": 8, "role": "enseignant"})
        response = self.client.get("/api/qcms/12")
        self.assertEqual(response.status_code, 403)
        self.fetch.assert_called_once_with("12")

    def test_qcm_owner_can_read_it(self):
        self.set_viewer({"id": 7, "role": "enseignant"})
        response = self.client.get("/api/qcms/12")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), self.fake_qcm)

    def test_administrator_can_read_it(self):
        self.set_viewer({"id": 1, "role": "admin"})
        response = self.client.get("/api/qcms/12")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), self.fake_qcm)


if __name__ == "__main__":
    unittest.main()
