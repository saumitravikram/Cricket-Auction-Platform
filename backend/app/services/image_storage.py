"""Store uploaded images: S3 when configured, otherwise the local uploads dir
(served by FastAPI at /uploads, proxied by nginx)."""
import asyncio
import os
import uuid

import aiofiles

from app.core.config import settings

# Extension comes from this allowlist, never from the client's filename.
ALLOWED_IMAGE_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024


class ImageError(ValueError):
    pass


async def save_image(content: bytes, content_type: str | None, key_prefix: str) -> str:
    """Validate and store an image. Returns its URL (S3) or /uploads/<file> path."""
    ext = ALLOWED_IMAGE_TYPES.get((content_type or "").lower())
    if not ext:
        raise ImageError("Image must be JPG, PNG, WEBP or GIF")
    if not content:
        raise ImageError("Empty file")
    if len(content) > MAX_IMAGE_BYTES:
        raise ImageError("File too large (max 5MB)")

    if settings.s3_enabled:
        from app.services.s3_service import upload_file

        url = await asyncio.to_thread(upload_file, content, key_prefix, content_type)
        if not url:
            raise ImageError("Upload to S3 failed")
        return url

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    filename = f"{uuid.uuid4()}.{ext}"
    async with aiofiles.open(os.path.join(settings.UPLOAD_DIR, filename), "wb") as f:
        await f.write(content)
    return f"/uploads/{filename}"
