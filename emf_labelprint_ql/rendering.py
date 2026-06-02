"""PIL-based label image rendering for Brother QL 62mm endless labels."""

from io import BytesIO
from pathlib import Path
from typing import Optional

import barcode  # type: ignore[import-untyped]
import qrcode  # type: ignore[import-untyped]
import qrcode.constants  # type: ignore[import-untyped]
from barcode.writer import ImageWriter  # type: ignore[import-untyped]
from PIL import Image, ImageDraw, ImageFont

LABEL_WIDTH = 696

_FONT_PATHS_BOLD = [
    "/Library/Fonts/Arial Bold.ttf",
    "/Library/Fonts/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _font(size: int) -> ImageFont.FreeTypeFont:
    for path in _FONT_PATHS_BOLD:
        try:
            return ImageFont.truetype(path, size)
        except (IOError, OSError):
            continue
    f = ImageFont.load_default(size=size)
    assert isinstance(f, ImageFont.FreeTypeFont)
    return f


def _make_qr(url: str, size: int) -> Image.Image:
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=0,
    )
    qr.add_data(url)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB").resize(
        (size, size), Image.Resampling.LANCZOS
    )


def _make_barcode(tag: str, width: int, height: int) -> Image.Image:
    writer = ImageWriter()
    code = barcode.get("code128", tag, writer=writer)
    bio = BytesIO()
    code.write(bio, options={"write_text": False, "module_height": 20})
    bio.seek(0)
    img = Image.open(bio).convert("RGB")
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    return img.resize((width, height), Image.Resampling.LANCZOS)


def _draw_logo(  # pylint: disable=too-many-arguments
    draw: ImageDraw.ImageDraw, img: Image.Image, x: int, y: int, w: int, h: int
) -> None:
    """Draw EMF logo from file or fall back to styled text."""
    logo_path = Path(__file__).parent / "templates" / "emf_logo.png"
    if logo_path.exists():
        logo = Image.open(logo_path).convert("RGB")
        logo.thumbnail((w, h), Image.Resampling.LANCZOS)
        logo_x = x + (w - logo.width) // 2
        logo_y = y + (h - logo.height) // 2
        img.paste(logo, (logo_x, logo_y))
    else:
        font = _font(h - 8)
        draw.text((x + 4, y + 2), "EMF", font=font, fill="black")


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """Wrap text to fit within max_width pixels."""
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = (current + " " + word).strip()
        bbox = font.getbbox(candidate)
        if bbox[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def render_asset_label(tag: str, name: str, qr_url: str) -> Image.Image:  # pylint: disable=too-many-locals
    """Render a 696×330 px asset label image."""
    label_w, label_h = 696, 330
    sep_x = 182       # x of vertical separator / right edge of QR column
    sep_h = 260       # vertical separator height (above barcode)
    barcode_y = 260

    img = Image.new("RGB", (label_w, label_h), "white")
    draw = ImageDraw.Draw(img)

    # QR code (left column)
    qr = _make_qr(qr_url, 170)
    img.paste(qr, (5, (sep_h - 170) // 2))

    # Vertical separator
    draw.line([(sep_x, 0), (sep_x, sep_h)], fill="black", width=1)

    # Header / logo area (right of separator, y=0–50)
    _draw_logo(draw, img, x=185, y=0, w=label_w - 185, h=48)
    draw.line([(sep_x, 50), (label_w, 50)], fill="black", width=1)

    # Asset name (x=190, y=55–175)
    name_font = _font(38)
    name_lines = _wrap_text(name, name_font, label_w - 195)[:3]
    text_y = 58
    for line in name_lines:
        draw.text((190, text_y), line, font=name_font, fill="black")
        text_y += 42
    draw.line([(sep_x, 178), (label_w, 178)], fill="black", width=1)

    # Asset tag (x=190, y=183–255)
    tag_font = _font(30)
    draw.text((190, 188), tag, font=tag_font, fill="black")

    # Barcode divider + barcode
    draw.line([(0, barcode_y), (label_w, barcode_y)], fill="black", width=1)
    bc = _make_barcode(tag, label_w - 10, label_h - barcode_y - 8)
    img.paste(bc, (5, barcode_y + 4))

    return img


def render_box_label(  # pylint: disable=too-many-locals
    tag: str, name: str, qr_url: str, contents: Optional[str]
) -> Image.Image:
    """Render a 696×580 px box label image."""
    label_w, label_h = 696, 580
    header_h = 75
    name_y0, name_y1 = 80, 183
    mid_y0, mid_y1 = 188, 415
    tag_y0, tag_y1 = 420, 492
    barcode_y = 492
    qr_x = 490

    img = Image.new("RGB", (label_w, label_h), "white")
    draw = ImageDraw.Draw(img)

    # Header (full width)
    _draw_logo(draw, img, x=0, y=0, w=label_w, h=header_h)
    draw.line([(0, header_h), (label_w, header_h)], fill="black", width=1)

    # Asset name
    name_font = _font(48)
    name_lines = _wrap_text(name, name_font, label_w - 20)[:2]
    text_y = name_y0 + 2
    for line in name_lines:
        draw.text((10, text_y), line, font=name_font, fill="black")
        text_y += 52
    draw.line([(0, name_y1), (label_w, name_y1)], fill="black", width=1)

    # Contents (left side of middle section)
    if contents:
        content_lines = [line.strip() for line in contents.split("\n") if line.strip()][:8]
        contents_font = _font(22)
        text_y = mid_y0 + 4
        for line in content_lines:
            draw.text((10, text_y), line, font=contents_font, fill="black")
            text_y += 27

    # QR code (right side of middle section)
    qr_right = label_w - 15
    qr_size = min(qr_right - qr_x - 6, mid_y1 - mid_y0 - 6)
    qr = _make_qr(qr_url, qr_size)
    qr_paste_x = qr_x + (qr_right - qr_x - qr_size) // 2
    qr_paste_y = mid_y0 + (mid_y1 - mid_y0 - qr_size) // 2
    img.paste(qr, (qr_paste_x, qr_paste_y))

    draw.line([(0, mid_y1), (label_w, mid_y1)], fill="black", width=1)

    # Asset tag
    tag_font = _font(34)
    draw.text((10, tag_y0 + 4), tag, font=tag_font, fill="black")
    draw.line([(0, tag_y1), (label_w, tag_y1)], fill="black", width=1)

    # Barcode
    bc = _make_barcode(tag, label_w - 10, label_h - barcode_y - 8)
    img.paste(bc, (5, barcode_y + 4))

    return img
