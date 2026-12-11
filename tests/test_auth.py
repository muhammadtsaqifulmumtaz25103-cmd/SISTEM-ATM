from pathlib import Path
import tempfile
import unittest

from database.auth import has_password, set_password, validate_password, verify_password


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.credentials_path = Path(self.temp_dir.name) / "credentials.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_password_is_salted_persisted_and_verified(self):
        set_password("user-100", "contohKataSandi1", self.credentials_path)

        self.assertTrue(has_password("USER-100", self.credentials_path))
        self.assertTrue(
            verify_password("USER-100", "contohKataSandi1", self.credentials_path)
        )
        self.assertFalse(
            verify_password("USER-100", "kataSandiSalah", self.credentials_path)
        )
        stored = self.credentials_path.read_text(encoding="utf-8")
        self.assertNotIn("contohKataSandi1", stored)
        self.assertIn("pbkdf2_sha256", stored)

    def test_password_policy_rejects_short_or_oversized_passwords(self):
        with self.assertRaisesRegex(ValueError, "minimal 8 karakter"):
            validate_password("short")
        with self.assertRaisesRegex(ValueError, "maksimal 128 karakter"):
            validate_password("x" * 129)


if __name__ == "__main__":
    unittest.main()
