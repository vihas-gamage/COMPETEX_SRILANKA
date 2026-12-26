import io
import uuid
from pathlib import Path

from fastapi import UploadFile
from PIL import Image

from app.core.config import get_settings
from app.core.errors import AppError

ALLOWED_IMAGE_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}


async def save_validated_image(file: UploadFile, subdir: str = "posters") -> tuple[str, str, int]:
    """Validate uploaded image via Pillow header sniffing & size limit. Returns (rel_url, mime, size)."""
    settings = get_settings()
    max_bytes = settings.max_image_upload_mb * 1024 * 1024
    raw = await file.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise AppError(
            code="FILE_TOO_LARGE",
            message=f"Image exceeds maximum size of {settings.max_image_upload_mb} MB.",
            status_code=413,
        )
    if len(raw) < 16:
        raise AppError(code="INVALID_IMAGE", message="Uploaded file is empty or too small.", status_code=400)

    try:
        with Image.open(io.BytesIO(raw)) as img:
            img.verify()
            fmt = (img.format or "").upper()
    except Exception as exc:
        raise AppError(
            code="INVALID_IMAGE",
            message="Uploaded file is not a valid PNG, JPEG, or WebP image.",
            status_code=400,
        ) from exc

    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise AppError(
            code="UNSUPPORTED_MEDIA_TYPE",
            message=f"Unsupported image format {fmt}. Allowed: PNG, JPEG, WebP.",
            status_code=415,
        )

    ext = ALLOWED_IMAGE_FORMATS[fmt]
    target_dir = settings.upload_path / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    dest: Path = target_dir / filename
    dest.write_bytes(raw)
    mime = f"image/{'jpeg' if fmt == 'JPEG' else fmt.lower()}"
    return f"/uploads/{subdir}/{filename}", mime, len(raw)


async def save_validated_document(file: UploadFile, subdir: str = "docs") -> tuple[str, str, int]:
    """Validate uploaded PDF via magic bytes & size limit."""
    settings = get_settings()
    max_bytes = settings.max_doc_upload_mb * 1024 * 1024
    raw = await file.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise AppError(
            code="FILE_TOO_LARGE",
            message=f"Document exceeds maximum size of {settings.max_doc_upload_mb} MB.",
            status_code=413,
        )
    if not raw.startswith(b"%PDF-"):
        raise AppError(code="INVALID_DOCUMENT", message="Only valid PDF documents are accepted.", status_code=415)

    target_dir = settings.upload_path / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.pdf"
    (target_dir / filename).write_bytes(raw)
    return f"/uploads/{subdir}/{filename}", "application/pdf", len(raw)
