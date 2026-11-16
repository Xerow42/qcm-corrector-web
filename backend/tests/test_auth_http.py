
import importlib
import os
import sys
import types
import unittest
from unittest.mock import patch

from fastapi import APIRouter
from fastapi.testclient import TestClient

from security import issue_token


class AuthenticationHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fake_routes = types.ModuleType("api.routes")
        router = APIRouter()

        @router.get("/api/sessions")
        def sessions():
            return {"ok": True}

        @router.get("/api/sessions/{session_id}/results")
        def results(session_id: int):
            return {"ok": True}

        @router.get("/api/qcms/{qcm_id}")
        def qcm(qcm_id: int):
            return {"ok": True}

        @router.post("/api/auth/login")
        def login():
            return {"ok": True}

        @router.put("/answer-key")
        def update_answer_key():
            return {"ok": True}

        @router.post("/api/qcms/draft")
        def save_draft():
            return {"ok": True}

        fake_routes.router = router

        cls.secret_patch = patch.dict(os.environ, {
            "AUTH_SECRET": "test-secret-used-only-for-auth-http-unit-tests-12345"
        })
        cls.secret_patch.start()

        with patch.dict(sys.modules, {"api.routes": fake_routes}):
            cls.main_module = importlib.import_module("main")

        cls.client = TestClient(cls.main_module.app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.secret_patch.stop()

    def test_anonymous_requests_rejected(self):
        paths = (
            "/api/sessions",
            "/api/sessions/12/results",
            "/api/qcms/12",
        )

        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 401)

    def test_invalid_token_rejected(self):
        response = self.client.get(
            "/api/sessions",
            headers={"Authorization": "Bearer invalid-token"},
        )
        self.assertEqual(response.status_code, 401)

    def test_sensitive_write_routes_require_authentication(self):
        for method, path in (("PUT", "/answer-key"), ("POST", "/api/qcms/draft")):
            with self.subTest(path=path):
                self.assertEqual(self.client.request(method, path).status_code, 401)

    def test_authenticated_requests_allowed(self):
        token = issue_token(42, "enseignant")

        paths = (
            "/api/sessions",
            "/api/sessions/12/results",
            "/api/qcms/12",
        )

        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(
                    path,
                    headers={"Authorization": f"Bearer {token}"},
                )
                self.assertEqual(response.status_code, 200)

    def test_public_routes_stay_public(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(
            self.client.post("/api/auth/login").status_code,
            200,
        )


if __name__ == "__main__":
    unittest.main()
