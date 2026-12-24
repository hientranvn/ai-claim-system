"""File storage: keep every uploaded document so the claim officer can see the originals."""
from pathlib import Path
from typing import Tuple

from shared.config import STORAGE_DIR


def save_document(claim_id: int, file_name: str, data: bytes) -> Tuple[str, str]:
    """Save the original file and a PNG preview. Returns (file_path, preview_path)."""
    folder = STORAGE_DIR / f"claim_{claim_id}"
    folder.mkdir(parents=True, exist_ok=True)
    original = folder / Path(file_name).name
    original.write_bytes(data)

    preview = original.with_suffix(original.suffix + ".preview.png")
    if original.suffix.lower() == ".pdf":
        try:
            import pymupdf  # renders the first page of the PDF as an image
            doc = pymupdf.open(stream=data, filetype="pdf")
            doc[0].get_pixmap(dpi=110).save(str(preview))
        except Exception:
            preview = None
    else:
        preview = original  # photos are already images
    return str(original), str(preview) if preview else ""
