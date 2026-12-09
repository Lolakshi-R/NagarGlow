import base64
import io
import os
import uuid
from typing import Optional
from PIL import Image
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _optimize_and_save(image_bytes: bytes, dest_path: str, max_size=(1600, 1600)) -> None:
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with Image.open(io.BytesIO(image_bytes)) as img:
        if img.mode in ("RGBA", "P") and dest_path.lower().endswith((".jpg", ".jpeg")):
            img = img.convert("RGB")
        img.thumbnail(max_size)
        img.save(dest_path, optimize=True, quality=85)


def save_uploaded_image(
    file: Optional[FileStorage], upload_root: str, subfolder: str = "complaints"
) -> Optional[str]:
    """Save a multipart uploaded image and return its relative static path."""
    if not file or not file.filename:
        return None
    if not allowed_file(file.filename):
        return None

    clean_name = secure_filename(file.filename)
    ext = clean_name.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    target_dir = os.path.join(upload_root, subfolder)
    dest_path = os.path.join(target_dir, unique_name)

    raw_bytes = file.read()
    if not raw_bytes:
        return None

    try:
        _optimize_and_save(raw_bytes, dest_path)
    except Exception:
        os.makedirs(target_dir, exist_ok=True)
        with open(dest_path, "wb") as fp:
            fp.write(raw_bytes)

    return f"uploads/{subfolder}/{unique_name}"


def save_base64_image(
    data_url: Optional[str], upload_root: str, subfolder: str = "complaints"
) -> Optional[str]:
    """Decode and save a base64 camera capture data URL."""
    if not data_url or not isinstance(data_url, str) or "base64," not in data_url:
        return None

    header, encoded = data_url.split("base64,", 1)
    ext = "jpg"
    if "image/png" in header:
        ext = "png"
    elif "image/webp" in header:
        ext = "webp"

    try:
        raw_bytes = base64.b64decode(encoded)
    except Exception:
        return None

    unique_name = f"{uuid.uuid4().hex}.{ext}"
    target_dir = os.path.join(upload_root, subfolder)
    dest_path = os.path.join(target_dir, unique_name)

    try:
        _optimize_and_save(raw_bytes, dest_path)
    except Exception:
        os.makedirs(target_dir, exist_ok=True)
        with open(dest_path, "wb") as fp:
            fp.write(raw_bytes)

    return f"uploads/{subfolder}/{unique_name}"
