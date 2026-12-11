
import ast
import os
import unittest
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from fastapi import HTTPException


BACKEND = Path(__file__).resolve().parents[1]
ROUTES = BACKEND / "api" / "routes.py"

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": int(os.getenv("QCM_TEST_DB_PORT", "55432")),
    "dbname": "qcm_security_test",
    "user": "qcm_test",
    "password": os.environ["QCM_TEST_DB_PASSWORD"],
    "row_factory": dict_row,
}


def test_connection():
    conn = psycopg.connect(**DB_CONFIG)

    with conn.cursor() as cur:
        cur.execute(
            "SELECT current_database(), current_user"
        )
        row = cur.fetchone()

    if row["current_database"] != "qcm_security_test":
        conn.close()
        raise RuntimeError("Wrong database!")

    if row["current_user"] != "qcm_test":
        conn.close()
        raise RuntimeError("Wrong database user!")

    return conn

class RollbackOnlyConnection:
    def __init__(self):
        self.conn = test_connection()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            self.conn.rollback()
        finally:
            self.conn.close()
        return False

    def cursor(self):
        return self.conn.cursor()

    def commit(self):
        pass
def load_sync_function():
    source = ROUTES.read_text(encoding="utf-8")
    tree = ast.parse(source)

    
    required_functions = {
        "_resolve_or_create_class_id",
        "_resolve_or_create_matiere_id",
        "_normalize_web_question",
        "_sync_web_qcm",
    }

    functions = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name in required_functions
    ]

    found = {node.name for node in functions}

    if found != required_functions:
        raise RuntimeError(
            f"Missing backend functions: {required_functions - found}"
        )

    module = ast.Module(
        body=functions,
        type_ignores=[],
    )


    namespace = {
        "HTTPException": HTTPException,
        "connect": test_connection,
        "_require_text": lambda value, field: (
            str(value).strip() if value
            else (_ for _ in ()).throw(
                HTTPException(400, f"Missing {field}")
            )
        ),
        "_qcm_type_from_web": lambda value: "classe",
        "_qcm_status_from_web": lambda value: "brouillon",
        "_normalize_web_question": lambda value, index: {
            "prompt": "Test question",
            "numero": 1,
            "points": 1,
            "type_question": "unique",
            "options": [],
        },
    }

    exec(compile(module, str(ROUTES), "exec"), namespace)
    return namespace["_sync_web_qcm"]


class PostgreSQLOwnershipTests(unittest.TestCase):

    def test_teacher_8_cannot_take_teacher_7_subject(self):
        source = ROUTES.read_text(encoding="utf-8")
        tree = ast.parse(source)

        function = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "_resolve_or_create_matiere_id"
        )

        module = ast.Module(
            body=[function],
            type_ignores=[],
        )

        namespace = {
            "HTTPException": HTTPException,
            "_require_text": lambda value, field: (
                str(value).strip() if value
                else (_ for _ in ()).throw(
                    HTTPException(400, f"Missing {field}")
                )
            ),
        }

        exec(compile(module, str(ROUTES), "exec"), namespace)
        resolve_subject = namespace[
            "_resolve_or_create_matiere_id"
        ]

        payload = {
            "subject_name": "TEST-Mathematics",
            "subject_coefficient": 5.0,
        }

        with test_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT coefficient, id_enseignant
                    FROM matiere
                    WHERE intitule = %s
                      AND id_classe = %s
                    """,
                    ("TEST-Mathematics", 1),
                )
                before = cur.fetchone()

                self.assertIsNotNone(before)
                self.assertEqual(before["id_enseignant"], 7)

                with self.assertRaises(HTTPException) as result:
                    resolve_subject(
                        cur,
                        payload,
                        1,
                        8,
                        {"id": 8, "role": "enseignant"},
                    )

                self.assertEqual(
                    result.exception.status_code,
                    403,
                )

                cur.execute(
                    """
                    SELECT coefficient, id_enseignant
                    FROM matiere
                    WHERE intitule = %s
                    AND id_classe = %s
                    """,
                    ("TEST-Mathematics", 1),
                )
                after = cur.fetchone()

                self.assertEqual(before, after)

            conn.rollback()

    def test_teacher_8_cannot_overwrite_teacher_7_qcm(self):
        sync = load_sync_function()

        payload = {
            "qcm": {
                "code": "TEST-QCM-001",
                "title": "UNAUTHORIZED OVERWRITE",
                "audience": "classe",
                "status": "brouillon",
                "questions": [
                    {
                        "prompt": "What is 2 + 2?",
                        "points": 1,
                        "options": [
                            {
                                "key": "A",
                                "text": "4",
                                "isCorrect": True,
                            },
                            {
                                "key": "B",
                                "text": "5",
                                "isCorrect": False,
                            },
                        ],
                    }
                ],
            }
        }

        viewer = {"id": 8, "role": "enseignant"}

        with test_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id_qcm, intitule, id_createur
                    FROM qcm
                    WHERE code = %s
                    """,
                    ("TEST-QCM-001",),
                )
                before = cur.fetchone()

        self.assertIsNotNone(before)
        self.assertEqual(before["id_createur"], 7)

        with self.assertRaises(HTTPException) as result:
            sync(payload, viewer)

        self.assertEqual(result.exception.status_code, 403)

        with test_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id_qcm, intitule, id_createur
                    FROM qcm
                    WHERE code = %s
                    """,
                    ("TEST-QCM-001",),
                )
                after = cur.fetchone()

        self.assertEqual(before, after)


    def test_transaction_rollback_restores_original_data(self):
        qcm_code = "TEST-QCM-001"
        subject_name = "TEST-Mathematics"

        # Read the original values.
        with test_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT intitule FROM qcm WHERE code = %s",
                    (qcm_code,),
                )
                original_qcm = cur.fetchone()

                cur.execute(
                    """
                    SELECT coefficient, id_enseignant
                    FROM matiere
                    WHERE intitule = %s
                      AND id_classe = %s
                    """,
                    (subject_name, 1),
                )
                original_subject = cur.fetchone()

        self.assertIsNotNone(original_qcm)
        self.assertIsNotNone(original_subject)

        # Deliberately interrupt a transaction.
        with self.assertRaisesRegex(
            RuntimeError, "Simulated transaction failure"
        ):
            with test_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE qcm
                        SET intitule = %s
                        WHERE code = %s
                        """,
                        ("TEMPORARY TITLE", qcm_code),
                    )

                    cur.execute(
                        """
                        UPDATE matiere
                        SET coefficient = %s
                        WHERE intitule = %s
                          AND id_classe = %s
                        """,
                        (99.0, subject_name, 1),
                    )

                    raise RuntimeError(
                        "Simulated transaction failure"
                    )

        # Confirm PostgreSQL rolled back both changes.
        with test_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT intitule FROM qcm WHERE code = %s",
                    (qcm_code,),
                )
                final_qcm = cur.fetchone()

                cur.execute(
                    """
                    SELECT coefficient, id_enseignant
                    FROM matiere
                    WHERE intitule = %s
                      AND id_classe = %s
                    """,
                    (subject_name, 1),
                )
                final_subject = cur.fetchone()

        self.assertEqual(original_qcm, final_qcm)
        self.assertEqual(original_subject, final_subject)

if __name__ == "__main__":
    unittest.main(verbosity=2)
