import ast
import unittest
from pathlib import Path

from fastapi import HTTPException


ROUTES_FILE = Path(__file__).resolve().parents[1] / "api" / "routes.py"


def load_subject_function():
    source = ROUTES_FILE.read_text(encoding="utf-8")
    module = ast.parse(source)
    selected = next(
        (node for node in module.body
         if isinstance(node, ast.FunctionDef)
         and node.name == "_resolve_or_create_matiere_id"),
        None,
    )
    if selected is None:
        raise AssertionError("_resolve_or_create_matiere_id not found in routes.py")
    namespace = {
        "HTTPException": HTTPException,
        "_require_text": lambda value, field: str(value) if value else (_ for _ in ()).throw(ValueError(field)),
    }
    code = compile(ast.Module(body=[selected], type_ignores=[]), str(ROUTES_FILE), "exec")
    exec(code, namespace)
    return namespace["_resolve_or_create_matiere_id"]


class FakeSubjectCursor:
    """Models the relevant PostgreSQL ON CONFLICT ownership decision."""

    def __init__(self, existing_teacher_id=None):
        self.existing_teacher_id = existing_teacher_id
        self.queries = []
        self.response = None

    def execute(self, sql, params):
        self.queries.append((sql, params))
        normalized = " ".join(sql.lower().split())
        if "insert into matiere" not in normalized:
            raise AssertionError("Expected INSERT INTO matiere")
        if "on conflict" not in normalized or "returning id_matiere" not in normalized:
            raise AssertionError("Expected PostgreSQL upsert with RETURNING")
        if "matiere.id_enseignant = excluded.id_enseignant" not in normalized:
            raise AssertionError("Expected owner constraint in ON CONFLICT")
        if "%s = 'admin'" not in normalized:
            raise AssertionError("Expected administrator exception in ON CONFLICT")
        if len(params) != 5:
            raise AssertionError("Expected subject, coefficient, class, teacher, role")
        _, _, _, requested_teacher, role = params
        if self.existing_teacher_id is None:
            self.response = {"id_matiere": 91}
        elif role == "admin" or self.existing_teacher_id == requested_teacher:
            self.response = {"id_matiere": 91}
        else:
            self.response = None

    def fetchone(self):
        return self.response


class SubjectOwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resolve_subject = staticmethod(load_subject_function())
        cls.payload = {"subject_name": "Mathematics", "subject_coefficient": 2}

    def test_new_subject_allowed_for_teacher(self):
        cursor = FakeSubjectCursor(existing_teacher_id=None)
        result = self.resolve_subject(cursor, self.payload, 4, 7, {"role": "enseignant", "id": 7})
        self.assertEqual(result, 91)

    def test_existing_subject_allowed_for_owner(self):
        cursor = FakeSubjectCursor(existing_teacher_id=7)
        result = self.resolve_subject(cursor, self.payload, 4, 7, {"role": "enseignant", "id": 7})
        self.assertEqual(result, 91)

    def test_other_teacher_cannot_take_subject(self):
        cursor = FakeSubjectCursor(existing_teacher_id=7)
        with self.assertRaises(HTTPException) as caught:
            self.resolve_subject(cursor, self.payload, 4, 8, {"role": "enseignant", "id": 8})
        self.assertEqual(caught.exception.status_code, 403)

    def test_admin_may_reassign_subject(self):
        cursor = FakeSubjectCursor(existing_teacher_id=7)
        result = self.resolve_subject(cursor, self.payload, 4, 8, {"role": "admin", "id": 1})
        self.assertEqual(result, 91)


if __name__ == "__main__":
    unittest.main()
