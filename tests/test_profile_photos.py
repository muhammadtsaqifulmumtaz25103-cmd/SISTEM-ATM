from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from database import (
    MAX_PROFILE_PHOTO_SIZE,
    delete_profile_photo,
    profile_photo_path,
    save_profile_photo,
)


def create_png():
    image = Image.new("RGB", (32, 24), color=(100, 120, 140))
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


class ProfilePhotoTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.photo_dir = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_saves_normalized_jpeg_and_deletes_it(self):
        path = save_profile_photo("user-100", create_png(), self.photo_dir)

        self.assertEqual(path.suffix, ".jpg")
        self.assertEqual(profile_photo_path("USER-100", self.photo_dir), path)
        with Image.open(path) as image:
            self.assertEqual(image.format, "JPEG")
            self.assertEqual(image.size, (32, 24))

        self.assertTrue(delete_profile_photo("USER-100", self.photo_dir))
        self.assertIsNone(profile_photo_path("USER-100", self.photo_dir))
        self.assertFalse(delete_profile_photo("USER-100", self.photo_dir))

    def test_rejects_invalid_and_oversized_images(self):
        for data, message in (
            (b"not an image", "tidak valid"),
            (b"x" * (MAX_PROFILE_PHOTO_SIZE + 1), "maksimal 2 MB"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                save_profile_photo("USER-100", data, self.photo_dir)


if __name__ == "__main__":
    unittest.main()
