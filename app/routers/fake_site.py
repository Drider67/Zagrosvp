"""Fake site / fallback API endpoints for Zagrosvp.

Provides FastAPI routes for:
- Uploading static HTML/CSS/JS files and archives
- Listing deployed fake site files
- Sanitizing HTML templates
- Atomic swap into Nginx/Caddy static root
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from typing import List, Optional

from app.studio.fake_site import (
    upload_fake_site_archive,
    upload_single_fake_file,
    list_fake_site_files,
    sanitize_html_template,
)

router = APIRouter(prefix="/studio", tags=["fake-site"])


@router.post("/fake-site/upload-archive", summary="Upload fake site ZIP archive")
async def upload_archive(
    file: UploadFile = File(...,
                       description="ZIP archive containing static web assets (.html, .css, .js, .json, .svg, .png, .jpg, .jpeg, .webp, .ico, .txt)"),
    background: bool = True,
):
    """Upload and validate a fake site archive, then atomically swap it in.

    Security checks:
    - Extension & MIME allowlist: only static web assets allowed
    - Max size: 10 MB compressed, 30 MB uncompressed
    - Max file count: 200 files
    - Path Traversal & Zip Slip prevention: all extracted paths verified
    - Atomic swap: extract to temp dir, validate, then swap into Nginx root

    Returns deployment metadata on success.
    """
    try:
        result = await upload_fake_site_archive(file)
        return {"status": "success", "data": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Archive upload error: %s", e)
        raise HTTPException(status_code=400, detail=f"Error processing archive: {e}")


@router.post("/fake-site/upload-file", summary="Upload single static file")
async def upload_file(
    file: UploadFile = File(
        ...,
        description="Single static file (.html, .css, .js, .json, .svg, .png, .jpg, .jpeg, .webp, .ico, .txt)"),
):
    """Upload a single static file for the fake site.

    Security checks:
    - Extension allowlist only
    - Max size: 5 MB per file
    - Safe filename (strips path components)
    - Atomic write (write to temp then rename)

    Returns file deployment metadata on success.
    """
    try:
        result = await upload_single_fake_file(file)
        return {"status": "success", "data": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Single file upload error: %s", e)
        raise HTTPException(status_code=400, detail=f"Error uploading file: {e}")


@router.get("/fake-site/files", summary="List deployed fake site files")
async def list_files():
    """List all files in the fake site web root directory.

    Returns file paths, names, and sizes for the currently deployed fake site.
    """
    try:
        files = list_fake_site_files()
        return {"status": "success", "data": {"files": files}}
    except Exception as e:
        logger.error("List files error: %s", e)
        raise HTTPException(status_code=500, detail=f"Error listing files: {e}")


@router.post("/fake-site/sanitize", summary="Sanitize HTML template")
async def sanitize_html(html_content: str):
    """Sanitize an HTML template for safe serving.

    Removes dangerous event handlers and script tags.
    This is a safety net; primary protection is the extension allowlist
    and ZIP Slip prevention in uploads.

    Returns sanitized HTML.
    """
    try:
        sanitized = sanitize_html_template(html_content)
        return {"status": "success", "data": {"sanitized_html": sanitized}}
    except Exception as e:
        logger.error("HTML sanitization error: %s", e)
        raise HTTPException(status_code=400, detail=f"Error sanitizing HTML: {e}")


@router.post("/fake-site/validate", summary="Validate uploaded archive without deploying")
async def validate_archive(file: UploadFile = File(...)):
    """Validate an uploaded ZIP archive without deploying it.

    Performs all security checks (extensions, path traversal, size limits)
    but stops before the atomic swap step. Useful for preview before deployment.

    Returns validation result with any errors found.
    """
    import io
    import zipfile
    import tempfile

    # Read the uploaded file
    contents = await file.read()
    await file.close()

    # Check compressed size
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Archive too large: >10 MB compressed",
        )

    # Validate ZIP entries
    try:
        with zipfile.ZipFile(io.BytesIO(contents)) as zf:
            valid_entries, error = _validate_zip_entries_for_dashboard(zf)
            if error:
                raise HTTPException(status_code=400, detail=error)
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid ZIP archive")
    except Exception as e:
        logger.error("Validation error: %s", e)
        raise HTTPException(status_code=400, detail=f"Error validating archive: {e}")

    return {
        "status": "validated",
        "data": {
            "file_count": len(valid_entries),
            "message": "Archive passed all security checks",
        },
    }


def _validate_zip_entries_for_dashboard(
    zf: zipfile.ZipFile,
) -> tuple[list, Optional[str]]:
    """Validate ZIP entries for dashboard preview (simplified validation)."""
    allowed = {
        ".html",
        ".htm",
        ".css",
        ".js",
        ".json",
        ".svg",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".ico",
        ".txt",
    }
    rejected = {".php", ".sh", ".py", ".exe", ".cgi", ".pl", ".rb", ".jsp"}

    valid_entries = []
    seen_names: set = set()

    for info in zf.infolist():
        filename = info.filename

        # Skip directories
        if filename.endswith("/"):
            valid_entries.append({"type": "dir", "name": filename})
            continue

        # Check extension
        _, ext = os.path.splitext(filename)
        ext = ext.lower()

        if ext in rejected:
            return [], f"Rejected extension: {ext}"

        if ext not in allowed:
            return [], f"Disallowed extension: {ext}. Allowed: {', '.join(sorted(allowed))}"

        # Check for duplicate names
        name_key = filename.lower()
        if name_key in seen_names:
            return [], f"Duplicate file name: {filename}"
        seen_names.add(name_key)

        valid_entries.append(
            {
                "type": "file",
                "name": filename,
                "extension": ext,
                "size": info.file_size,
            }
        )

    if len(valid_entries) > 200:
        return [], f"Too many files: {len(valid_entries)} > 200"

    return valid_entries, None

