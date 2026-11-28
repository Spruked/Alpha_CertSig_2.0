"""Classic (0-layer) certificate renderer.

A Classic certificate is just a certificate: no forensic layers, no
signatures in metadata, no verification claims. It is rendered from one of
the versioned designs in profiles/designs/classic.json, with generic fields
any organization can fill in (title, recipient, description, date,
organization, signatures, logo).
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any, Dict, List, Optional

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape, letter, portrait
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from ..errors import ConfigurationError
from ..versions import RENDERER_VERSION
from .images import export_images
from .ornament import BORDERS, seal

CLASSIC_DESIGNS_SCHEMA = "axiom.classic_designs/1"

FONT_FILES = {
    "cinzel": "cinzel-400-normal.ttf",
    "cinzel-bold": "cinzel-700-normal.ttf",
    "playfair": "playfair-display-400-normal.ttf",
    "playfair-bold": "playfair-display-700-normal.ttf",
    "playfair-italic": "playfair-display-400-italic.ttf",
    "cormorant": "cormorant-garamond-500-normal.ttf",
    "cormorant-semibold": "cormorant-garamond-600-normal.ttf",
    "cormorant-italic": "cormorant-garamond-500-italic.ttf",
    "garamond": "eb-garamond-400-normal.ttf",
    "garamond-semibold": "eb-garamond-600-normal.ttf",
    "garamond-italic": "eb-garamond-400-italic.ttf",
    "great-vibes": "great-vibes-400-normal.ttf",
    "pinyon": "pinyon-script-400-normal.ttf",
    "alex-brush": "alex-brush-400-normal.ttf",
    "marcellus": "marcellus-400-normal.ttf",
    "montserrat-light": "montserrat-300-normal.ttf",
    "montserrat": "montserrat-500-normal.ttf",
    "montserrat-bold": "montserrat-700-normal.ttf",
    "blackletter": "unifrakturmaguntia-400-normal.ttf",
    "josefin-light": "josefin-sans-300-normal.ttf",
    "josefin": "josefin-sans-600-normal.ttf",
}

_registered: set = set()


def register_fonts(fonts_dir: Path) -> None:
    for name, filename in FONT_FILES.items():
        key = f"axiom-{name}"
        if key in _registered:
            continue
        path = Path(fonts_dir) / filename
        if not path.is_file():
            raise ConfigurationError(f"Font file missing: {path}")
        pdfmetrics.registerFont(TTFont(key, str(path)))
        _registered.add(key)


def _font(name: str) -> str:
    if name not in FONT_FILES:
        raise ConfigurationError(f"Unknown font '{name}'. Available: {', '.join(sorted(FONT_FILES))}")
    return f"axiom-{name}"


def load_designs(path: Path) -> Dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != CLASSIC_DESIGNS_SCHEMA:
        raise ConfigurationError(f"{path} is not a {CLASSIC_DESIGNS_SCHEMA} file.")
    designs = {d["id"]: d for d in data["designs"]}
    for design in designs.values():
        if design["border"] not in BORDERS:
            raise ConfigurationError(f"Design '{design['id']}' uses unknown border '{design['border']}'.")
        for font in design["fonts"].values():
            _font(font)
    return {"version": data["version"], "designs": designs}


def _fit(c, text: str, font: str, size: float, max_width: float, minimum: float = 10) -> float:
    while size > minimum and c.stringWidth(text, font, size) > max_width:
        size -= 0.5
    return size


def _wrap(c, text: str, font: str, size: float, width: float) -> List[str]:
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if c.stringWidth(trial, font, size) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class ClassicCertificateRenderer:
    def __init__(self, designs_path: Path, fonts_dir: Path):
        register_fonts(fonts_dir)
        catalog = load_designs(designs_path)
        self.catalog_version = catalog["version"]
        self.designs = catalog["designs"]

    def render(self, content: Dict[str, Any], output_dir: Path, file_stem: str, seed: str) -> Dict[str, Path]:
        design = self.designs.get(content.get("design_id", ""))
        if design is None:
            raise ConfigurationError(
                f"Unknown design '{content.get('design_id')}'. Available: {', '.join(self.designs)}"
            )
        pal = {k: HexColor(v) for k, v in design["palette"].items()}
        fonts = {k: _font(v) for k, v in design["fonts"].items()}
        page = landscape(letter) if design["orientation"] == "landscape" else portrait(letter)
        W, H = page
        is_land = design["orientation"] == "landscape"
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = output_dir / f"{file_stem}_CLASSIC.pdf"
        rng = random.Random(int.from_bytes(hashlib.sha256(seed.encode()).digest()[:16], "big"))

        c = canvas.Canvas(str(pdf_path), pagesize=page, invariant=1)
        c.setTitle(content.get("title") or "Certificate")
        c.setAuthor(content.get("organization") or "")
        c.setCreator(f"Axiom classic renderer {RENDERER_VERSION} / design {design['id']}")

        # paper
        c.setFillColor(pal["paper"])
        c.rect(0, 0, W, H, stroke=0, fill=1)
        if design.get("texture", True):
            for _ in range(900):
                c.setFillColor(pal["ink"], alpha=rng.uniform(0.008, 0.03))
                c.circle(rng.random() * W, rng.random() * H, rng.uniform(0.3, 1.4), stroke=0, fill=1)
        if design.get("background_rosette"):
            c.saveState()
            c.setStrokeColor(pal["accent"], alpha=0.10)
            c.setLineWidth(0.35)
            cx, cy = W / 2, H * (0.55 if is_land else 0.56)
            radius = min(W, H) * 0.3
            for k in range(16):
                path = c.beginPath()
                for i in range(721):
                    t = 2 * math.pi * i / 720
                    r = radius * (0.72 + 0.12 * math.sin(14 * t + k * math.pi / 8))
                    x, y = cx + r * math.cos(t), cy + r * math.sin(t)
                    path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
                c.drawPath(path, stroke=1, fill=0)
            c.restoreState()

        # border
        m = 0.42 * inch
        c.saveState()
        BORDERS[design["border"]](c, (m, m, W - m, H - m), pal["ink"], pal["accent"])
        c.restoreState()

        # content column: measured first, then centered between the top
        # border and the seal so the page reads balanced.
        cx = W / 2
        seal_cfg = design.get("seal", {"style": "rosette"})
        seal_y = (1.42 if is_land else 2.45) * inch
        seal_r = (0.6 if is_land else 0.64) * inch
        has_seal = seal_cfg.get("style", "rosette") != "none"
        top_y = H - 0.95 * inch
        bottom_y = (seal_y + seal_r + 0.35 * inch) if has_seal else (1.18 if is_land else 1.25) * inch + 0.75 * inch

        logo = content.get("logo")
        org = (content.get("organization") or "").upper()
        title = content.get("title") or "Certificate of Achievement"
        if design.get("title_case", "upper") == "upper":
            title = title.upper()
        line = content.get("presentation_line") or "This certificate is proudly presented to"
        recipient = content.get("recipient") or ""
        description = content.get("description") or ""

        gap_org, gap_title, gap_line, gap_name = (0.70, 0.64, 0.98, 0.80) if is_land else (0.66, 0.62, 0.95, 0.80)
        desc_width = (6.4 if is_land else 5.0) * inch
        dsize, lines = 14.0, []
        if description:
            max_lines = 3 if is_land else 4
            lines = _wrap(c, description, fonts["body"], dsize, desc_width)
            while len(lines) > max_lines and dsize > 10:
                dsize -= 0.5
                lines = _wrap(c, description, fonts["body"], dsize, desc_width)
            lines = lines[:max_lines]
        height = (0.78 * inch if logo else 0) + (gap_org * inch if org else 0) + (gap_title + gap_line) * inch
        if lines:
            height += gap_name * inch + (len(lines) - 1) * dsize * 1.4
        cursor = top_y - max(0.0, (top_y - bottom_y - height) / 2)

        if logo:
            size = 0.62 * inch
            c.drawImage(str(logo), cx - size / 2, cursor - size * 0.55, width=size, height=size,
                        preserveAspectRatio=True, mask="auto")
            cursor -= 0.78 * inch
        if org:
            c.setFillColor(pal["muted"])
            size = _fit(c, org, fonts["organization"], 12.5, W - 3.0 * inch, 8)
            c.setFont(fonts["organization"], size)
            c.drawCentredString(cx, cursor, org, charSpace=2.2)
            cursor -= gap_org * inch

        tsize = _fit(c, title, fonts["title"], design.get("title_size", 40), W - (3.0 if is_land else 1.9) * inch, 18)
        c.setFillColor(pal["ink"])
        c.setFont(fonts["title"], tsize)
        c.drawCentredString(cx, cursor, title, charSpace=design.get("title_tracking", 1.0))
        cursor -= gap_title * inch

        c.setFillColor(pal["muted"])
        c.setFont(fonts["body_italic"], 16)
        c.drawCentredString(cx, cursor, line)
        cursor -= gap_line * inch

        ssize = _fit(c, recipient, fonts["script"], design.get("script_size", 58), W - (3.2 if is_land else 2.0) * inch, 22)
        c.setFillColor(pal["ink"])
        c.setFont(fonts["script"], ssize)
        c.drawCentredString(cx, cursor, recipient)
        rule = (5.2 if is_land else 4.2) * inch
        c.setStrokeColor(pal["accent"])
        c.setLineWidth(1.1)
        c.line(cx - rule / 2, cursor - 0.24 * inch, cx + rule / 2, cursor - 0.24 * inch)
        c.setFillColor(pal["accent"])
        c.circle(cx, cursor - 0.24 * inch, 2.2, stroke=0, fill=1)

        if lines:
            cursor -= gap_name * inch
            c.setFillColor(pal["ink"])
            c.setFont(fonts["body"], dsize)
            for text in lines:
                c.drawCentredString(cx, cursor, text)
                cursor -= dsize * 1.4

        # seal
        seal_text = content.get("seal_text") or content.get("organization") or ""
        seal(c, seal_cfg.get("style", "rosette"), cx, seal_y, seal_r, pal["accent"], pal.get("seal_ribbon", pal["ink"]),
             pal["paper"], seal_text[:34], fonts["organization"], content.get("seal_center") or seal_cfg.get("center", "star"))

        # signature and date blocks
        sig_y = (1.18 if is_land else 1.25) * inch
        left_x, right_x = (W * 0.24, W * 0.76) if is_land else (W * 0.27, W * 0.73)
        line_w = (2.35 if is_land else 2.0) * inch
        signatures = list(content.get("signatures") or [])[:2]
        date = content.get("date") or ""
        blocks = []
        if len(signatures) == 2:
            blocks = [(left_x, signatures[0]), (right_x, signatures[1])]
        else:
            blocks = [(left_x, {"name": date, "title": "Date", "is_date": True})]
            blocks.append((right_x, signatures[0] if signatures else {"name": "", "title": "Signature"}))
        for x, block in blocks:
            c.setStrokeColor(pal["ink"])
            c.setLineWidth(0.8)
            c.line(x - line_w / 2, sig_y, x + line_w / 2, sig_y)
            if block.get("image"):
                c.drawImage(str(block["image"]), x - line_w / 2, sig_y + 2, width=line_w, height=0.45 * inch,
                            preserveAspectRatio=True, mask="auto")
            elif block.get("name") and not block.get("is_date"):
                c.setFillColor(pal["ink"])
                c.setFont(fonts["script"], _fit(c, block["name"], fonts["script"], 24, line_w, 12))
                c.drawCentredString(x, sig_y + 6, block["name"])
            if block.get("is_date") and block.get("name"):
                c.setFillColor(pal["ink"])
                c.setFont(fonts["body"], 13)
                c.drawCentredString(x, sig_y + 6, block["name"])
            c.setFillColor(pal["muted"])
            label = block.get("title", "")
            if not block.get("is_date") and block.get("name") and block.get("image"):
                label = f"{block['name']}, {label}" if label else block["name"]
            c.setFont(fonts["body"], 10.5)
            c.drawCentredString(x, sig_y - 14, _clip(c, label, fonts["body"], 10.5, line_w + 20))
        if len(signatures) == 2 and date:
            c.setFillColor(pal["muted"])
            c.setFont(fonts["body"], 10.5)
            c.drawCentredString(cx, seal_y - seal_r - 0.3 * inch, date)

        c.save()
        artifacts = {"pdf": pdf_path}
        artifacts.update(export_images(pdf_path, output_dir, mat_color=design.get("nft_mat", "#1B1F24")))
        return artifacts


def _clip(c, text: str, font: str, size: float, width: float) -> str:
    if c.stringWidth(text, font, size) <= width:
        return text
    while text and c.stringWidth(text + "...", font, size) > width:
        text = text[:-1]
    return text + "..."
