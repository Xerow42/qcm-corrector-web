import ast
import unittest
from pathlib import Path

from fastapi import HTTPException

ROUTES_FILE = Path(__file__).resolve().parents[1] / "api" / "routes.py"


class StopBeforeWrite(Exception):
    pass


class FakeCursor:
    def __init__(self, owner_id, subject_teacher_id):
        self.owner_id = owner_id
        self.subject_teacher_id = subject_teacher_id
        self.statements = []
        self.select_seen = False

    def execute(self, sql, params=None):
        normalized = " ".join(sql.lower().split())
        self.statements.append(normalized)
        if "select" in normalized and "from qcm" in normalized and "for update" in normalized:
            self.select_seen = True
            self.row = {"id_qcm": 55, "id_createur": self.owner_id,
                        "subject_teacher_id": self.subject_teacher_id}
            return
        if normalized.startswith(("update ", "delete ", "insert ")):
            raise StopBeforeWrite("Stopped at first database write")
        raise AssertionError("Unexpected SQL before ownership check: " + normalized[:120])

    def fetchone(self):
        if not self.select_seen:
            raise AssertionError("Ownership row was not queried")
        return self.row

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


class FakeConnection:
    def __init__(self, cursor):
        self.test_cursor = cursor
        self.committed = False

    def cursor(self):
        return self.test_cursor

    def commit(self):
        self.committed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


def load_sync_function(connection, calls):
    tree = ast.parse(ROUTES_FILE.read_text(encoding="utf-8"))
    function = next((n for n in tree.body if isinstance(n, ast.FunctionDef)
                     and n.name == "_sync_web_qcm"), None)
    if function is None:
        raise AssertionError("Could not find _sync_web_qcm in backend/api/routes.py")

    def resolve_class(cur, context):
        calls.append("resolve_class")
        return 3

    def resolve_subject(cur, context, class_id, teacher_id, viewer):
        calls.append("resolve_subject")
        return 4

    namespace = {
        "HTTPException": HTTPException,
        "connect": lambda: connection,
        "_require_text": lambda value, name: value if value else (_ for _ in ()).throw(ValueError(name)),
        "_qcm_type_from_web": lambda _: "classe",
        "_qcm_status_from_web": lambda _: "brouillon",
        "_normalize_web_question": lambda question, index: question,
        "_resolve_teacher_id": lambda cur, context: (_ for _ in ()).throw(AssertionError("Teacher ID should come from authenticated viewer")),
        "_resolve_or_create_class_id": resolve_class,
        "_resolve_or_create_matiere_id": resolve_subject,
    }
    compiled = compile(ast.Module(body=[function], type_ignores=[]), str(ROUTES_FILE), "exec")
    exec(compiled, namespace)
    return namespace["_sync_web_qcm"]


class QCMOverwriteAuthorizationTests(unittest.TestCase):
    def make_case(self, owner_id, subject_teacher_id):
        cursor = FakeCursor(owner_id, subject_teacher_id)
        connection = FakeConnection(cursor)
        calls = []
        function = load_sync_function(connection, calls)
        payload = {
            "qcm": {
                "code": "EXAM-2026-A",
                "title": "Fictional exam",
                "audience": "classe",
                "teacherId": 99,
                "questions": [{"prompt": "Sample question", "options": []}],
            }
        }
        viewer = {"role": "enseignant", "id": 7}
        return function, payload, viewer, cursor, connection, calls

    def test_other_professor_cannot_overwrite_qcm(self):
        fn, payload, viewer, cursor, conn, calls = self.make_case(8, 8)
        with self.assertRaises(HTTPException) as caught:
            fn(payload, viewer)
        self.assertEqual(caught.exception.status_code, 403)
        self.assertTrue(cursor.select_seen)
        self.assertEqual(calls, [], "Class/subject resolution must occur after ownership check")
        self.assertFalse(conn.committed)
        self.assertFalse(any(s.startswith(("update ", "insert ", "delete ")) for s in cursor.statements))

    def test_subject_owned_by_other_professor_blocks_overwrite(self):
        fn, payload, viewer, cursor, conn, calls = self.make_case(7, 8)
        with self.assertRaises(HTTPException) as caught:
            fn(payload, viewer)
        self.assertEqual(caught.exception.status_code, 403)
        self.assertEqual(calls, [])
        self.assertFalse(conn.committed)
        self.assertFalse(any(s.startswith(("update ", "insert ", "delete ")) for s in cursor.statements))

    def test_owner_can_reach_update_path(self):
        fn, payload, viewer, cursor, conn, calls = self.make_case(7, 7)
        with self.assertRaises(StopBeforeWrite):
            fn(payload, viewer)
        self.assertTrue(cursor.select_seen)
        self.assertEqual(calls, ["resolve_class", "resolve_subject"])
        self.assertTrue(any(s.startswith("update qcm") for s in cursor.statements))
        self.assertFalse(conn.committed)


if __name__ == "__main__":
    unittest.main()
