"""Image companions for every certificate.

- Print images: the PDF page rasterized at 300 DPI (PNG and JPEG).
- Marketplace image: a square PNG (default 3000 x 3000) with the whole
  certificate fitted, uncropped, on a mat. Marketplaces display item images
  as 1:1 squares, so a square image is never cropped in a grid. The
  certificate itself is the artwork; the mat only pads it to square.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Dict

from PIL import Image

MARKETPLACE_SIZE = 3000
MARKETPLACE_PADDING = 0.06  # fraction of the square left as mat on the long side


def _rasterize(pdf_path: Path, dpi: int = 300) -> Image.Image:
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    document = fitz.open(str(pdf_path))
    try:
        if len(document) != 1:
            raise ValueError("Certificate image export requires exactly one PDF page.")
        pixmap = document[0].get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72), alpha=False)
        return Image.open(BytesIO(pixmap.tobytes("png"))).convert("RGB")
    finally:
        document.close()


def export_images(pdf_path: Path, output_dir: Path, mat_color: str = "#1B1F24",
                  size: int = MARKETPLACE_SIZE) -> Dict[str, Path]:
    page = _rasterize(pdf_path)
    png_path = output_dir / f"{pdf_path.stem}.png"
    jpeg_path = output_dir / f"{pdf_path.stem}.jpg"
    page.save(str(png_path), format="PNG", dpi=(300, 300), optimize=True)
    page.save(str(jpeg_path), format="JPEG", quality=95, optimize=True, dpi=(300, 300))

    inner = int(size * (1 - 2 * MARKETPLACE_PADDING))
    scale = min(inner / page.width, inner / page.height)
    fitted = page.resize((round(page.width * scale), round(page.height * scale)), Image.LANCZOS)
    square = Image.new("RGB", (size, size), mat_color)
    square.paste(fitted, ((size - fitted.width) // 2, (size - fitted.height) // 2))
    nft_path = output_dir / f"{pdf_path.stem}_NFT_{size}.png"
    square.save(str(nft_path), format="PNG", optimize=True)
    return {"png": png_path, "jpeg": jpeg_path, "nft_image": nft_path}
