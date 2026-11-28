"""Forensic certificate renderer.

Ported from True_Mark forge v2.0 (forensic_renderer.py). The 13 governed
layers, their order and their characteristics are preserved. What changed:

- Brand-agnostic: house name, labels, officer, seal text, palettes and
  artwork come from the BrandProfile. Nothing names a product.
- Deterministic: every randomized forensic artifact (parchment texture,
  watermark rotation, baseline drift, micro-noise) draws from a random
  stream seeded by the certificate's record hash and the layer name. The
  same record always renders byte-identical PDFs; different records differ.
- No hidden state: the issue date, verification URL and status come from
  the record, not the machine clock; QR codes are built in memory.
- Layout: the QR code no longer overlaps the officer signature, the logo
  clears the corner serial, and the seal serial sits beneath the seal.
"""

from __future__ import annotations

import hashlib
import random
from pathlib import Path
from typing import Dict, Optional

import qrcode
from PIL import Image, ImageChops
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from ..config import BrandProfile
from ..frame_catalog import get_frame, get_frame_asset_path
from ..layer_profiles import get_layer_profile
from ..versions import RENDERER_VERSION
from .images import export_images

PAGE = landscape(letter)


class ForensicCertificateRenderer:
    """Renders one of the six governed prime depths (2, 3, 5, 7, 11, 13)."""

    def __init__(self, brand: BrandProfile, frames_dir: Path):
        self.brand = brand
        self.frames_dir = Path(frames_dir)
        self._image_cache: Dict[str, Image.Image] = {}
        self._seed = b""
        self.colors = self._palette(None)

    # ------------------------------------------------------------------ setup

    def _rng(self, stream: str) -> random.Random:
        digest = hashlib.sha256(self._seed + b"|" + stream.encode("utf-8")).digest()
        return random.Random(int.from_bytes(digest[:16], "big"))

    def _palette(self, palette_key: Optional[str]) -> Dict[str, Color]:
        values = dict(self.brand.palette)
        if palette_key and palette_key in self.brand.class_palettes:
            values.update(self.brand.class_palettes[palette_key])
        return {name: HexColor(value) for name, value in values.items()}

    # ----------------------------------------------------------------- render

    def render(self, data: Dict, output_dir: Path, seed: str) -> Dict[str, Path]:
        """Render the certificate. Returns {"pdf": path} plus png/jpeg when requested."""
        self._seed = seed.encode("utf-8")
        certificate_number = data["certificate_number"]
        suffix = "DEMONSTRATION" if data.get("demonstration") else "OFFICIAL"
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{certificate_number}_{suffix}.pdf"

        selected_frame = get_frame(data.get("frame_id"))
        layer_profile = get_layer_profile(data.get("layer_count", 13))
        nft_backed = bool(data.get("nft_backed"))
        self.colors = self._palette(data.get("palette_key") if nft_backed else None)

        c = canvas.Canvas(str(output_path), pagesize=PAGE, invariant=1)
        c.setTitle(f"{self.brand.house_name.title()} Certificate {certificate_number}")
        c.setAuthor(self.brand.pdf_author)
        c.setCreator(f"Axiom renderer {RENDERER_VERSION}")
        c.setSubject(f"Certificate of Authenticity - {certificate_number} - {selected_frame['frame_id']}")

        layer_ids = {layer["id"] for layer in layer_profile["layers"]}
        if "substrate" in layer_ids:
            self._draw_parchment_base(c)
        if "content" in layer_ids:
            self._draw_forensic_header(c, title=data.get("asset_title", "Digital Asset"))
            self._draw_data_grid(c, data)
            self._draw_public_security_metadata(c, data)
        if "frame" in layer_ids:
            self._draw_guilloche_border(c, selected_frame["frame_id"])
        self._draw_corner_serials(c, certificate_number)
        # The watermark is the brand signature on every NFT-backed certificate,
        # independent of forensic depth (forge v2.0 rule).
        if "watermark" in layer_ids or nft_backed:
            self._draw_watermark(
                c,
                opacity=0.28 if nft_backed else 0.12,
                rotation_variation=True,
                tint_nft=nft_backed,
                variant=data.get("watermark_variant", "signature"),
            )
        if "timestamp" in layer_ids:
            self._draw_timestamp_block(c, data)
        if "seal" in layer_ids:
            self._draw_embossed_seal(c, certificate_number)
        if "verification_qr" in layer_ids:
            self._draw_verification_qr(c, data["verification_url"])
        if "signature" in layer_ids or data.get("demonstration"):
            # Demonstrations may show a presentation-only signature below
            # layer 8; it is not issuer authentication (forge v2.0 rule).
            self._draw_officer_signature(c, data)
        if "micro_pattern" in layer_ids:
            self._draw_micro_pattern(c)
        if "micro_noise" in layer_ids:
            self._add_micro_noise(c, intensity=0.015)
        if "manifest" in layer_ids:
            self._draw_manifest_block(c, data)
        if "cryptographic_metadata" in layer_ids:
            self._embed_crypto_metadata(c, data)
        if "verification_block" in layer_ids:
            self._draw_verification_block(c, data)
        if data.get("demonstration"):
            self._draw_demonstration_notice(c)
        c.save()

        artifacts = {"pdf": output_path}
        artifacts.update(self._export_image_companions(output_path, output_dir))
        return artifacts

    # ------------------------------------------------------------- artifacts

    def _export_image_companions(self, pdf_path: Path, output_dir: Path) -> Dict[str, Path]:
        """300 DPI print images plus the square marketplace image."""
        return export_images(pdf_path, output_dir, mat_color=self.brand.nft_mat_color)

    def _draw_demonstration_notice(self, c: canvas.Canvas):
        w, _ = PAGE
        c.saveState()
        c.setFillColor(HexColor("#9A3412"))
        c.setFont("Helvetica-Bold", 7)
        c.drawCentredString(w / 2, 12, "DEMONSTRATION ARTIFACT — NOT ISSUED, NOT REGISTERED, NOT VALID FOR VERIFICATION")
        c.restoreState()

    # ---------------------------------------------------------------- layer 1

    def _draw_parchment_base(self, c: canvas.Canvas):
        """Procedural parchment with seeded texture noise."""
        w, h = PAGE
        c.setFillColor(self.colors["parchment"])
        c.rect(0, 0, w, h, fill=True, stroke=False)
        rng = self._rng("substrate")
        c.saveState()
        for _ in range(500):
            x = rng.random() * w
            y = rng.random() * h
            alpha = rng.uniform(0.01, 0.03)
            size = rng.uniform(0.5, 2)
            c.setFillColorRGB(0.9, 0.85, 0.7, alpha=alpha)
            c.circle(x, y, size, fill=True, stroke=False)
        c.restoreState()

    # ---------------------------------------------------------------- layer 3

    def _draw_guilloche_border(self, c: canvas.Canvas, frame_id: Optional[str] = None):
        """Selected SVG frame layered over the deterministic fallback border."""
        frame_file = get_frame_asset_path(self.frames_dir, frame_id)
        self._draw_simple_border(c, frame_id)
        if frame_file.exists():
            try:
                from reportlab.graphics import renderPDF
                from svglib.svglib import svg2rlg

                drawing = svg2rlg(str(frame_file))
                if drawing is not None:
                    renderPDF.draw(drawing, c, 0, 0)
            except Exception:
                pass  # fallback border already drawn

    def _draw_simple_border(self, c: canvas.Canvas, frame_id: Optional[str] = None):
        w, h = PAGE
        frame = get_frame(frame_id)
        margin = 0.5 * inch
        c.saveState()
        c.setStrokeColor(self.colors["gold"])
        c.setLineWidth(6 if frame["group"] == "heavy_elite" else 3)
        c.rect(margin, margin, w - 2 * margin, h - 2 * margin)
        c.setLineWidth(1 if frame["group"] != "ultra_minimal" else 0.5)
        c.rect(margin + 5, margin + 5, w - 2 * margin - 10, h - 2 * margin - 10)
        corner_size = 30
        for x, y in ((margin, h - margin), (w - margin, h - margin), (margin, margin), (w - margin, margin)):
            c.circle(x, y, corner_size / 2, fill=False, stroke=True)
        if frame["group"] == "modern_tech":
            c.setLineWidth(0.8)
            c.setStrokeColor(self.colors["primary_blue"])
            for x in range(int(margin + 24), int(w - margin - 20), 26):
                for y in (margin + 18, h - margin - 18):
                    self._draw_hexagon(c, x, y, 10)
            for y in range(int(margin + 42), int(h - margin - 40), 24):
                for x in (margin + 18, w - margin - 18):
                    self._draw_hexagon(c, x, y, 10)
        elif frame["group"] == "ornamental":
            c.setLineWidth(0.9)
            c.setStrokeColor(self.colors["gold"])
            for x in range(int(margin + 25), int(w - margin - 20), 22):
                c.circle(x, margin + 18, 5, fill=False, stroke=True)
                c.circle(x, h - margin - 18, 5, fill=False, stroke=True)
            for y in range(int(margin + 42), int(h - margin - 40), 22):
                c.circle(margin + 18, y, 5, fill=False, stroke=True)
                c.circle(w - margin - 18, y, 5, fill=False, stroke=True)
        c.restoreState()

    @staticmethod
    def _draw_hexagon(c: canvas.Canvas, x: float, y: float, radius: float):
        from math import cos, pi, sin

        path = c.beginPath()
        for index in range(6):
            angle = pi / 3 * index
            px, py = x + radius * cos(angle), y + radius * sin(angle)
            if index == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)
        path.close()
        c.drawPath(path, fill=False, stroke=True)

    # ---------------------------------------------------------------- layer 4

    def _tinted_watermark(self, source: Path, color: Color) -> Image.Image:
        """Recolor the visible pixels of a white-on-transparent watermark."""
        key = f"tint:{source}:{color.hexval()}"
        if key not in self._image_cache:
            with Image.open(source) as original:
                rgba = original.convert("RGBA")
            solid = Image.new("RGBA", rgba.size, (int(color.red * 255), int(color.green * 255), int(color.blue * 255), 255))
            solid.putalpha(rgba.getchannel("A"))
            self._image_cache[key] = solid
        return self._image_cache[key]

    def _draw_watermark(self, c, opacity: float, rotation_variation: bool, tint_nft: bool = False, variant: str = "signature"):
        """Brand watermark with seeded rotational variance."""
        w, h = PAGE
        tree_file = self.brand.assets.get("watermark_compact" if variant == "compact" else "watermark_signature")
        if tree_file is None:
            tree_file = self.brand.assets.get("watermark_signature")
        if tree_file is None:
            self._draw_simple_watermark(c, opacity)
            return
        rotation = self._rng("watermark").uniform(-1.5, 1.5) if rotation_variation else 0
        c.saveState()
        c.setFillAlpha(opacity)
        c.translate(w * 0.5, h * 0.5)
        c.rotate(rotation)
        img_width = w * (0.32 if variant == "compact" else 0.4)
        if variant == "compact":
            c.setStrokeColor(self.colors["watermark"])
            c.setLineWidth(1.1)
            c.circle(0, 0, img_width * 0.34, fill=False, stroke=True)
            c.circle(0, 0, img_width * 0.30, fill=False, stroke=True)
        if tint_nft:
            image = ImageReader(self._tinted_watermark(tree_file, self.colors["watermark"]))
        else:
            image = str(tree_file)
        c.drawImage(image, -img_width / 2, -img_width / 2, width=img_width, height=img_width,
                    preserveAspectRatio=True, mask="auto")
        c.restoreState()

    def _draw_simple_watermark(self, c: canvas.Canvas, opacity: float):
        w, h = PAGE
        c.saveState()
        c.setStrokeColorRGB(0.3, 0.5, 0.3, alpha=opacity)
        c.setLineWidth(20)
        trunk_x, trunk_base, trunk_top = w / 2, h * 0.3, h * 0.6
        c.line(trunk_x, trunk_base, trunk_x, trunk_top)
        c.setFillColorRGB(0.2, 0.6, 0.2, alpha=opacity)
        path = c.beginPath()
        path.moveTo(trunk_x - 80, trunk_top - 20)
        path.lineTo(trunk_x + 80, trunk_top - 20)
        path.lineTo(trunk_x, trunk_top + 100)
        path.close()
        c.drawPath(path, fill=True, stroke=False)
        c.restoreState()

    # ---------------------------------------------------------------- layer 2

    def _draw_forensic_header(self, c: canvas.Canvas, title: str):
        """Header with seeded baseline drift."""
        w, h = PAGE
        logo = self.brand.assets.get("logo")
        if logo is not None:
            # Lowered so it clears the top-left corner serial.
            size = 0.62 * inch
            c.drawImage(str(logo), 0.95 * inch, h - 1.45 * inch, width=size, height=size,
                        preserveAspectRatio=True, mask="auto")
        house = self.brand.house_name
        c.setFont("Times-Bold", 52)
        c.setFillColor(self.colors["primary_blue"])
        text_width = c.stringWidth(house, "Times-Bold", 52)
        c.drawString((w - text_width) / 2, h - 1.6 * inch, house)
        if self.brand.registered_mark:
            c.setFont("Times-Bold", 24)
            c.drawString((w + text_width) / 2 + 5, h - 1.5 * inch, "®")
        c.setFont("Times-Bold", 22)
        c.drawCentredString(w / 2, h - 2.1 * inch, self.brand.subtitle)
        c.setStrokeColor(self.colors["gold"])
        c.setLineWidth(2)
        c.line(1.5 * inch, h - 2.3 * inch, w - 1.5 * inch, h - 2.3 * inch)
        c.setFont("Times-Bold", 16)
        c.setFillColor(self.colors["dark_slate"])
        drift = self._rng("header-drift").uniform(-0.3, 0.3)
        if len(title) > 50:
            title = title[:47] + "..."
        c.drawCentredString(w / 2, h - 2.7 * inch + drift, title)

    def _draw_data_grid(self, c: canvas.Canvas, data: Dict):
        """Data fields with seeded baseline drift (typed-document characteristic)."""
        w, h = PAGE
        y_start = h - 3.25 * inch
        left_margin = 1.2 * inch
        label_width = 2.2 * inch
        rng = self._rng("data-grid")
        row = 0
        for label, value in data["display_fields"]:
            y_pos = y_start - row * 0.36 * inch
            c.setFont("Times-Bold", 11)
            c.setFillColor(self.colors["primary_blue"])
            c.drawString(left_margin, y_pos, label)
            c.setFont("Courier-Bold", 10)
            c.setFillColor(Color(0, 0, 0))
            c.drawString(left_margin + label_width, y_pos + rng.uniform(-0.2, 0.2), str(value))
            row += 1

    # ---------------------------------------------------------------- layer 6

    def _seal_image(self, source: Path) -> Image.Image:
        """Remove a near-black presentation background without touching the source file."""
        key = f"seal:{source}"
        if key not in self._image_cache:
            with Image.open(source) as original:
                rgba = original.convert("RGBA")
            red, green, blue, alpha = rgba.split()
            brightest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
            keep = brightest.point(lambda v: 255 if v >= 90 else 0)
            rgba.putalpha(ImageChops.darker(alpha, keep))
            self._image_cache[key] = rgba
        return self._image_cache[key]

    def _draw_embossed_seal(self, c: canvas.Canvas, serial: str):
        w, h = PAGE
        seal_size = 1.7 * inch
        seal_x = w - seal_size - 0.8 * inch
        seal_y = 0.55 * inch
        seal = self.brand.assets.get("seal")
        if seal is not None:
            image = ImageReader(self._seal_image(seal)) if self.brand.seal_knockout_dark_background else str(seal)
            c.drawImage(image, seal_x, seal_y, width=seal_size, height=seal_size, mask="auto")
        else:
            self._draw_procedural_seal(c, seal_x + seal_size / 2, seal_y + seal_size / 2, seal_size / 2)
        # Serial impression, now set beneath the seal instead of across its artwork.
        c.saveState()
        c.setFillColor(self.colors["brown"])
        c.setFont("Courier-Bold", 7)
        c.drawCentredString(seal_x + seal_size / 2, seal_y - 0.14 * inch, serial[:32])
        c.restoreState()

    def _draw_procedural_seal(self, c: canvas.Canvas, x: float, y: float, radius: float):
        c.saveState()
        c.setFillColor(self.colors["gold"])
        c.setStrokeColor(self.colors["brown"])
        c.setLineWidth(2)
        c.circle(x, y, radius, fill=True, stroke=True)
        c.setFillColorRGB(0.9, 0.8, 0.3)
        c.circle(x, y, radius * 0.8, fill=True, stroke=True)
        c.setFillColor(self.colors["brown"])
        points = 8
        for i in range(points):
            x1 = x + radius * 0.3 * (1 if i % 2 == 0 else 0.6) * (1 if i < points / 2 else -1)
            y1 = y + radius * 0.3 * (1 if i % 2 == 0 else 0.6) * (1 if i < points / 2 else -1)
            c.circle(x1, y1, 3, fill=True, stroke=False)
        lines = self.brand.seal_text or [self.brand.house_name]
        c.setFont("Times-Bold", 10)
        c.drawCentredString(x, y - 5, lines[0])
        if len(lines) > 1:
            c.setFont("Times-Bold", 8)
            c.drawCentredString(x, y - 18, lines[1])
        c.restoreState()

    # ---------------------------------------------------------------- layer 7

    def _draw_verification_qr(self, c: canvas.Canvas, verification_link: str):
        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
        qr.add_data(verification_link)
        qr.make(fit=True)
        image = qr.make_image(fill_color="black", back_color="white").get_image().convert("RGB")
        qr_size = 1.3 * inch
        c.drawImage(ImageReader(image), 1.0 * inch, 0.55 * inch, width=qr_size, height=qr_size, mask="auto")
        c.setFont("Courier-Bold", 8)
        c.setFillColor(Color(0, 0, 0))
        c.drawCentredString(1.0 * inch + qr_size / 2, 0.37 * inch, "Scan to Verify")

    # ---------------------------------------------------------------- layer 8

    def _draw_officer_signature(self, c: canvas.Canvas, data: Dict):
        """Officer and date block, moved right so it clears the QR code."""
        sig_y = 1.15 * inch
        officer_left, officer_right = 2.75 * inch, 5.25 * inch
        date_left, date_right = 5.6 * inch, 7.0 * inch
        c.setFillColor(Color(0, 0, 0))
        c.setStrokeColor(Color(0, 0, 0))
        c.line(officer_left, sig_y, officer_right, sig_y)
        c.line(date_left, sig_y, date_right, sig_y)
        c.setFont("Times-Roman", 9)
        officer_center = (officer_left + officer_right) / 2
        date_center = (date_left + date_right) / 2
        c.drawCentredString(officer_center, sig_y - 0.2 * inch, "Authorized Officer")
        c.drawCentredString(date_center, sig_y - 0.2 * inch, "Date")
        officer = data.get("officer") or ""
        size = 10.0
        while size > 6 and c.stringWidth(officer, "Helvetica-Oblique", size) > officer_right - officer_left:
            size -= 0.5
        c.setFont("Helvetica-Oblique", size)
        c.setFillColor(self.colors["dark_slate"])
        c.drawCentredString(officer_center, sig_y + 0.05 * inch, officer)
        c.setFont("Courier-Bold", 10)
        c.drawCentredString(date_center, sig_y + 0.05 * inch, data["issue_date"])

    # ---------------------------------------------------------------- layer 5

    def _draw_timestamp_block(self, c: canvas.Canvas, data: Dict):
        w, h = PAGE
        time = data["time_evidence"]
        c.saveState()
        c.setFillColor(self.colors["dark_slate"])
        c.setFont("Courier-Bold", 8)
        x = 6.1 * inch
        c.drawString(x, h - 4.25 * inch, f"{time['display_label']}: {time['display_value']}")
        c.drawString(x, h - 4.45 * inch, f"{time['display_ns_label']}: {time['time_ns']}")
        c.restoreState()

    def _draw_corner_serials(self, c: canvas.Canvas, certificate_number: str) -> None:
        w, h = PAGE
        c.saveState()
        c.setFillColor(self.colors["primary_blue"])
        c.setFont("Courier-Bold", 6.5)
        margin = 0.68 * inch
        c.drawString(margin, h - margin, certificate_number)
        c.drawRightString(w - margin, h - margin, certificate_number)
        c.drawString(margin, 0.20 * inch, certificate_number)
        c.drawRightString(w - margin, 0.20 * inch, certificate_number)
        c.restoreState()

    def _draw_public_security_metadata(self, c: canvas.Canvas, data: Dict):
        """Only the approved public security fields."""
        w, h = PAGE
        c.saveState()
        c.setFillColor(self.colors["dark_slate"])
        c.setFont("Courier-Bold", 7)
        x = 6.1 * inch
        c.drawString(x, h - 4.72 * inch, f"VERIFICATION STATUS: {data['verification_status']}")
        c.drawString(x, h - 4.92 * inch, f"RECORD HASH: {str(data['record_hash'])[:48]}")
        c.drawString(x, h - 5.12 * inch, f"{self.brand.verification_id_label}: {data['certificate_number']}")
        c.restoreState()

    # ---------------------------------------------------------------- layer 9

    def _draw_micro_pattern(self, c: canvas.Canvas):
        w, h = PAGE
        c.saveState()
        c.setStrokeColorRGB(0.06, 0.18, 0.45, alpha=0.22)
        c.setLineWidth(0.25)
        for index in range(0, int(w), 9):
            c.line(index, 0.55 * inch, index + 42, 0.55 * inch + 42)
            c.line(w - index, h - 0.55 * inch, w - index - 42, h - 0.55 * inch - 42)
        c.restoreState()

    # ---------------------------------------------------------------- layer 10

    def _add_micro_noise(self, c: canvas.Canvas, intensity: float):
        """Seeded micro-dot field (certificate-hash-derived noise, module F16)."""
        w, h = PAGE
        rng = self._rng("micro-noise")
        c.saveState()
        c.setLineWidth(0.005)
        for _ in range(800):
            x = rng.random() * w
            y = rng.random() * h
            alpha = intensity * rng.random()
            c.setStrokeColorRGB(0, 0, 0, alpha=alpha)
            c.line(x, y, x + 0.005 * inch, y + 0.005 * inch)
        c.restoreState()

    # ---------------------------------------------------------------- layer 11

    def _draw_manifest_block(self, c: canvas.Canvas, data: Dict):
        """Record reference; the signed record, not the PDF, is authoritative."""
        c.saveState()
        c.setFillColor(self.colors["dark_slate"])
        c.setFont("Courier", 6)
        c.drawString(4.0 * inch, 0.38 * inch, f"RECORD HASH: {str(data['record_hash'])[:48]}")
        c.restoreState()

    # ---------------------------------------------------------------- layer 12

    def _embed_crypto_metadata(self, c: canvas.Canvas, data: Dict):
        """Near-invisible signature text for forensic extraction."""
        c.saveState()
        c.setFillColorRGB(1, 1, 1, alpha=0.01)
        c.setFont("Courier", 6)
        c.drawString(10, 10, f"SIG:{str(data['record_signature'])[:64]}")
        c.restoreState()

    # ---------------------------------------------------------------- layer 13

    def _draw_verification_block(self, c: canvas.Canvas, data: Dict):
        c.saveState()
        c.setStrokeColor(self.colors["gold"])
        c.setLineWidth(1)
        box_x, box_y, box_width = 5.35 * inch, 1.55 * inch, 2.2 * inch
        c.roundRect(box_x, box_y, box_width, 0.62 * inch, 5, stroke=1, fill=0)
        c.setFillColor(self.colors["primary_blue"])
        c.setFont("Helvetica-Bold", 7)
        c.drawCentredString(box_x + box_width / 2, box_y + 0.39 * inch, "INDEPENDENT VERIFICATION")
        c.setFont("Courier", 6)
        c.drawCentredString(box_x + box_width / 2, box_y + 0.19 * inch, str(data["certificate_number"])[:32])
        c.restoreState()
