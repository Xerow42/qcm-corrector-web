import ast
import unittest
from pathlib import Path

from fastapi import HTTPException


ROUTES = Path(__file__).resolve().parents[1] / "api" / "routes.py"


def load_endpoint(name):
    source = ast.parse(ROUTES.read_text(encoding="utf-8"))
    node = next(item for item in source.body if isinstance(item, ast.FunctionDef) and item.name == name)
    node.decorator_list = []
    namespace = {
        "Body": lambda *args, **kwargs: None,
        "HTTPException": HTTPException,
        "_resolve_viewer": lambda: None,
        "_sync_web_qcm": lambda payload, viewer: {"payload": payload, "viewer": viewer},
        "_save_web_qcm_draft": lambda payload, viewer: {"payload": payload, "viewer": viewer},
    }
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(ROUTES), "exec"), namespace)
    return namespace[name], namespace


class QcmEndpointRegressionTests(unittest.TestCase):
    def test_sync_passes_authenticated_viewer(self):
        endpoint, namespace = load_endpoint("sync_qcm_from_web")
        viewer = {"id": 7, "role": "enseignant"}
        namespace["_resolve_viewer"] = lambda: viewer
        self.assertEqual(endpoint({"qcm": {}})["viewer"], viewer)

    def test_draft_requires_authentication(self):
        endpoint, _ = load_endpoint("save_qcm_draft_from_web")
        with self.assertRaises(HTTPException) as result:
            endpoint({})
        self.assertEqual(result.exception.status_code, 401)

    def test_draft_passes_authenticated_viewer(self):
        endpoint, namespace = load_endpoint("save_qcm_draft_from_web")
        viewer = {"id": 7, "role": "enseignant"}
        namespace["_resolve_viewer"] = lambda: viewer
        self.assertEqual(endpoint({"qcm": {}})["viewer"], viewer)


if __name__ == "__main__":
    unittest.main()
