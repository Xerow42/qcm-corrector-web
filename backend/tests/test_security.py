import os
import unittest
from unittest.mock import patch
from fastapi import HTTPException
from security import hash_password, verify_password, issue_token, verify_token

class SecurityTests(unittest.TestCase):
    def test_hash_and_verify(self):
        stored = hash_password("GoodPassword123!")
        self.assertTrue(verify_password("GoodPassword123!", stored))
        self.assertFalse(verify_password("wrong", stored))
        self.assertFalse(verify_password("legacy_plaintext", "legacy_plaintext"))
    def test_tokens(self):
        with patch.dict(os.environ, {"AUTH_SECRET": "test-only-random-string-longer-than-thirtytwo-characters"}):
            token = issue_token(42, "enseignant")
            self.assertEqual(verify_token(token)["sub"], 42)
            with self.assertRaises(HTTPException):
                verify_token(token + "tampered")
            with self.assertRaises(HTTPException):
                verify_token("invalid")

    def test_expired_token_is_rejected(self):
        with patch.dict(os.environ, {"AUTH_SECRET": "test-only-random-string-longer-than-thirtytwo-characters"}):
            with patch("security.time.time", return_value=1000):
                token = issue_token(42, "enseignant")
            with patch("security.time.time", return_value=1000 + 8 * 3600 + 1):
                with self.assertRaises(HTTPException) as result:
                    verify_token(token)
            self.assertEqual(result.exception.status_code, 401)

if __name__ == "__main__": unittest.main()
