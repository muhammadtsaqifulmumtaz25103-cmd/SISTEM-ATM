"""Local storage for validated customer profile photos."""

from __future__ import annotations

from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import tempfile

from PIL import Image, ImageOps, UnidentifiedImageError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROFILE_PHOTO_DIR = PROJECT_ROOT / "data" / "profiles"
MAX_PROFILE_PHOTO_SIZE = 2 * 1024 * 1024
MAX_PROFILE_PHOTO_PIXELS = 16_000_000


def _photo_path(account_id: str, directory: str | Path) -> Path:
    normalized_id = str(account_id).strip().upper()
    if not normalized_id:
        raise ValueError("ID nasabah tidak boleh kosong.")
    filename = sha256(normalized_id.encode("utf-8")).hexdigest()
    return Path(directory) / f"{filename}.jpg"


def profile_photo_path(
    account_id: str,
    directory: str | Path = DEFAULT_PROFILE_PHOTO_DIR,
) -> Path | None:
    """Return the stored profile photo path, if one exists."""
    path = _photo_path(account_id, directory)
    return path if path.is_file() else None


def save_profile_photo(
    account_id: str,
    image_data: bytes,
    directory: str | Path = DEFAULT_PROFILE_PHOTO_DIR,
) -> Path:
    """Validate, normalize, and atomically save a profile photo as a JPEG."""
    if not image_data:
        raise ValueError("Pilih foto profil terlebih dahulu.")
    if len(image_data) > MAX_PROFILE_PHOTO_SIZE:
        raise ValueError("Ukuran foto maksimal 2 MB.")

    try:
        with Image.open(BytesIO(image_data)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Format foto harus JPG, PNG, atau WEBP.")
            if image.width * image.height > MAX_PROFILE_PHOTO_PIXELS:
                raise ValueError("Resolusi foto terlalu besar.")
            image.verify()

        with Image.open(BytesIO(image_data)) as image:
            image.load()
            normalized = ImageOps.exif_transpose(image).convert("RGB")
            normalized.thumbnail((512, 512))
            output = BytesIO()
            normalized.save(output, format="JPEG", quality=88, optimize=True)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("File foto tidak valid atau tidak dapat dibaca.") from error

    target = _photo_path(account_id, directory)
    target.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.stem}_",
        suffix=".tmp",
        dir=str(target.parent),
    )
    try:
        with os.fdopen(file_descriptor, "wb") as handle:
            handle.write(output.getvalue())
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, target)
    except Exception:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)
        raise
    return target


def delete_profile_photo(
    account_id: str,
    directory: str | Path = DEFAULT_PROFILE_PHOTO_DIR,
) -> bool:
    """Delete the stored profile photo, returning whether one existed."""
    path = _photo_path(account_id, directory)
    if not path.is_file():
        return False
    path.unlink()
    return True
