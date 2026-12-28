#!/usr/bin/env python3
"""
User Guide & Product Handover PowerPoint (.pptx) Generator.

Run with strictly pinned dependencies from requirements.txt:
  uv run --with-requirements requirements.txt python build_user_ppt.py \
      --manifest docs/.docs-manifest.json --out docs/user-guide.pptx
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# Editorial Enterprise Palette (Anti-AI-Slop: crisp slate, teal accent, warm amber callout)
C_DARK = RGBColor(15, 23, 42)        # #0F172A Deep Slate
C_DARK_ALT = RGBColor(30, 41, 59)    # #1E293B Slate 800
C_BG = RGBColor(248, 250, 252)       # #F8FAFC Soft Paper
C_CARD = RGBColor(255, 255, 255)     # #FFFFFF Pure Card
C_BORDER = RGBColor(226, 232, 240)   # #E2E8F0 Slate 200
C_TEXT = RGBColor(15, 23, 42)        # #0F172A Body Dark
C_MUTED = RGBColor(71, 85, 105)      # #475569 Slate 600
C_ACCENT = RGBColor(13, 148, 136)    # #0D9488 Teal 600
C_ACCENT_SOFT = RGBColor(240, 253, 250)  # #F0FDFA Teal 50
C_AMBER = RGBColor(217, 119, 6)      # #D97706 Amber 600
C_AMBER_SOFT = RGBColor(255, 251, 235)   # #FFFBEB Amber 50
C_WHITE = RGBColor(255, 255, 255)

FONT_HEAD = "Segoe UI Semibold"
FONT_BODY = "Segoe UI"


def pick_text(val: Any, lang: str = "id") -> str:
    if isinstance(val, dict):
        return str(val.get(lang) or val.get("id") or val.get("en") or "")
    return str(val or "")


def set_bg(slide: Any, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide: Any, kicker: str, title: str, slide_num: int, project_name: str) -> None:
    set_bg(slide, C_BG)
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_ACCENT
    bar.line.fill.background()

    # Kicker
    tb_k = slide.shapes.add_textbox(Inches(0.7), Inches(0.32), Inches(9.5), Inches(0.3))
    tf_k = tb_k.text_frame
    tf_k.word_wrap = True
    p_k = tf_k.paragraphs[0]
    p_k.text = kicker.upper()
    p_k.font.name = FONT_HEAD
    p_k.font.size = Pt(11)
    p_k.font.color.rgb = C_ACCENT

    # Main Title
    tb_t = slide.shapes.add_textbox(Inches(0.7), Inches(0.6), Inches(11.8), Inches(0.6))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    p_t = tf_t.paragraphs[0]
    p_t.text = title
    p_t.font.name = FONT_HEAD
    p_t.font.size = Pt(26)
    p_t.font.color.rgb = C_TEXT

    # Footer line & caption
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(6.95), Inches(11.933), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = C_BORDER
    line.line.fill.background()

    tb_f = slide.shapes.add_textbox(Inches(0.7), Inches(7.02), Inches(9.0), Inches(0.3))
    p_f = tb_f.text_frame.paragraphs[0]
    p_f.text = f"{project_name}  •  User Documentation"
    p_f.font.name = FONT_BODY
    p_f.font.size = Pt(10)
    p_f.font.color.rgb = C_MUTED

    tb_n = slide.shapes.add_textbox(Inches(11.6), Inches(7.02), Inches(1.033), Inches(0.3))
    p_n = tb_n.text_frame.paragraphs[0]
    p_n.alignment = PP_ALIGN.RIGHT
    p_n.text = f"{slide_num}"
    p_n.font.name = FONT_HEAD
    p_n.font.size = Pt(10)
    p_n.font.color.rgb = C_MUTED


def add_card(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor = C_CARD,
    border_color: RGBColor = C_BORDER,
) -> Any:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1)
    return shape


def build_cover_slide(prs: Presentation, manifest: dict[str, Any], lang: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)

    project = manifest.get("project", {})
    ppt_cfg = manifest.get("userPpt", {})
    name = project.get("name", "Application")
    version = project.get("version", "1.0.0")
    gen_date = project.get("generatedAt", "")
    tagline = pick_text(project.get("tagline", ""), lang)
    subtitle = ppt_cfg.get("subtitle") or ("Panduan Pengguna & Dokumentasi Aplikasi" if lang == "id" else "User Guide & Application Documentation")
    audience = ppt_cfg.get("audience") or "Business Users & Stakeholders"

    # Left vertical accent bar
    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = C_ACCENT
    accent.line.fill.background()

    # Subtle geometric panel on right
    panel = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.1), Inches(1.2), Inches(3.6), Inches(5.1))
    panel.adjustments[0] = 0.05
    panel.fill.solid()
    panel.fill.fore_color.rgb = C_DARK_ALT
    panel.line.color.rgb = RGBColor(51, 65, 85)
    panel.line.width = Pt(1)

    # Metadata inside right panel
    meta_box = slide.shapes.add_textbox(Inches(9.45), Inches(1.6), Inches(2.9), Inches(4.3))
    tf_m = meta_box.text_frame
    tf_m.word_wrap = True
    meta_items = [
        ("DOCUMENT TYPE", "User Guide & Handover Deck"),
        ("TARGET AUDIENCE", audience),
        ("VERSION", f"v{version}"),
        ("GENERATED", gen_date or "Latest"),
    ]
    for idx, (label, value) in enumerate(meta_items):
        p_lbl = tf_m.paragraphs[0] if idx == 0 else tf_m.add_paragraph()
        p_lbl.text = label
        p_lbl.font.name = FONT_HEAD
        p_lbl.font.size = Pt(10)
        p_lbl.font.color.rgb = C_ACCENT
        p_lbl.space_before = Pt(14 if idx > 0 else 0)

        p_val = tf_m.add_paragraph()
        p_val.text = str(value)
        p_val.font.name = FONT_BODY
        p_val.font.size = Pt(14)
        p_val.font.color.rgb = C_WHITE
        p_val.space_before = Pt(2)

    # Badge
    badge = add_card(slide, 0.9, 1.35, 3.2, 0.42, fill_color=C_ACCENT, border_color=C_ACCENT)
    tf_b = badge.text_frame
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_b = tf_b.paragraphs[0]
    p_b.alignment = PP_ALIGN.CENTER
    p_b.text = "USER DOCUMENTATION"
    p_b.font.name = FONT_HEAD
    p_b.font.size = Pt(11)
    p_b.font.color.rgb = C_WHITE

    # Title
    tb_title = slide.shapes.add_textbox(Inches(0.9), Inches(2.05), Inches(7.8), Inches(1.6))
    tf_title = tb_title.text_frame
    tf_title.word_wrap = True
    p_title = tf_title.paragraphs[0]
    p_title.text = name
    p_title.font.name = FONT_HEAD
    p_title.font.size = Pt(42)
    p_title.font.color.rgb = C_WHITE

    # Subtitle
    tb_sub = slide.shapes.add_textbox(Inches(0.9), Inches(3.55), Inches(7.7), Inches(0.8))
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    p_sub = tf_sub.paragraphs[0]
    p_sub.text = subtitle
    p_sub.font.name = FONT_HEAD
    p_sub.font.size = Pt(20)
    p_sub.font.color.rgb = RGBColor(148, 163, 184)

    # Tagline
    if tagline:
        tb_tag = slide.shapes.add_textbox(Inches(0.9), Inches(4.5), Inches(7.7), Inches(1.5))
        tf_tag = tb_tag.text_frame
        tf_tag.word_wrap = True
        p_tag = tf_tag.paragraphs[0]
        p_tag.text = tagline
        p_tag.font.name = FONT_BODY
        p_tag.font.size = Pt(15)
        p_tag.font.color.rgb = RGBColor(203, 213, 225)


def build_overview_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Ringkasan Aplikasi & Manfaat Utama" if lang == "id" else "Application Overview & Key Benefits"
    add_header(slide, "01 / Overview", title, slide_num, name)

    overview = manifest.get("userPpt", {}).get("overview", [])[:4]
    if not overview:
        overview = [pick_text(manifest.get("project", {}).get("tagline", ""), lang) or "Application overview."]

    count = len(overview)
    cols = 2 if count > 2 else max(1, count)
    rows = (count + cols - 1) // cols
    gap = 0.35
    total_w = 11.933
    total_h = 5.15
    card_w = (total_w - gap * (cols - 1)) / cols
    card_h = (total_h - gap * (rows - 1)) / rows

    for i, item in enumerate(overview):
        r = i // cols
        c = i % cols
        left = 0.7 + c * (card_w + gap)
        top = 1.45 + r * (card_h + gap)
        add_card(slide, left, top, card_w, card_h)

        # Number pill
        pill = add_card(slide, left + 0.3, top + 0.28, 0.55, 0.42, fill_color=C_ACCENT_SOFT, border_color=C_ACCENT)
        tf_p = pill.text_frame
        tf_p.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_p = tf_p.paragraphs[0]
        p_p.alignment = PP_ALIGN.CENTER
        p_p.text = f"0{i + 1}"
        p_p.font.name = FONT_HEAD
        p_p.font.size = Pt(13)
        p_p.font.color.rgb = C_ACCENT

        tb = slide.shapes.add_textbox(Inches(left + 0.3), Inches(top + 0.85), Inches(card_w - 0.6), Inches(card_h - 1.1))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = pick_text(item, lang)
        p.font.name = FONT_BODY
        p.font.size = Pt(16)
        p.font.color.rgb = C_TEXT

    return slide_num + 1


def build_roles_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    roles = manifest.get("userPpt", {}).get("roles", [])
    if not roles:
        return slide_num

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Peran Pengguna & Hak Akses" if lang == "id" else "User Roles & Permissions"
    add_header(slide, "02 / Access Control", title, slide_num, name)

    rows = min(len(roles), 7) + 1
    table_shape = slide.shapes.add_table(rows, 2, Inches(0.7), Inches(1.55), Inches(11.933), Inches(min(5.0, 0.65 * rows)))
    table = table_shape.table
    table.columns[0].width = Inches(3.2)
    table.columns[1].width = Inches(8.733)

    headers = ("Peran / Role", "Hak Akses & Tanggung Jawab") if lang == "id" else ("Role", "Permissions & Responsibilities")
    for col_idx, h_text in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_DARK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h_text
        p.font.name = FONT_HEAD
        p.font.size = Pt(13)
        p.font.color.rgb = C_WHITE

    for r_idx, role in enumerate(roles[:7], start=1):
        bg = C_CARD if r_idx % 2 == 1 else C_ACCENT_SOFT
        c0 = table.cell(r_idx, 0)
        c1 = table.cell(r_idx, 1)
        for c in (c0, c1):
            c.fill.solid()
            c.fill.fore_color.rgb = bg
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
        p0 = c0.text_frame.paragraphs[0]
        p0.text = pick_text(role.get("name", ""), lang)
        p0.font.name = FONT_HEAD
        p0.font.size = Pt(13)
        p0.font.color.rgb = C_TEXT

        p1 = c1.text_frame.paragraphs[0]
        p1.text = pick_text(role.get("permissions", ""), lang)
        p1.font.name = FONT_BODY
        p1.font.size = Pt(13)
        p1.font.color.rgb = C_MUTED

    return slide_num + 1


def build_journey_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    journey = manifest.get("userPpt", {}).get("userJourney", [])
    if not journey:
        return slide_num

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Alur Penggunaan End-to-End" if lang == "id" else "End-to-End User Journey"
    add_header(slide, "03 / User Flow", title, slide_num, name)

    steps = journey[:5]
    n = len(steps)
    gap = 0.25
    card_w = (11.933 - gap * (n - 1)) / n

    for idx, st in enumerate(steps):
        left = 0.7 + idx * (card_w + gap)
        add_card(slide, left, 1.8, card_w, 4.4)

        # Step circle badge
        circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left + 0.25), Inches(2.05), Inches(0.55), Inches(0.55))
        circle.fill.solid()
        circle.fill.fore_color.rgb = C_ACCENT
        circle.line.fill.background()
        tf_c = circle.text_frame
        tf_c.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_c = tf_c.paragraphs[0]
        p_c.alignment = PP_ALIGN.CENTER
        p_c.text = str(idx + 1)
        p_c.font.name = FONT_HEAD
        p_c.font.size = Pt(15)
        p_c.font.color.rgb = C_WHITE

        tb = slide.shapes.add_textbox(Inches(left + 0.25), Inches(2.8), Inches(card_w - 0.5), Inches(3.15))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = pick_text(st.get("step", f"Step {idx + 1}"), lang)
        p1.font.name = FONT_HEAD
        p1.font.size = Pt(15)
        p1.font.color.rgb = C_TEXT

        p2 = tf.add_paragraph()
        p2.text = pick_text(st.get("detail", ""), lang)
        p2.font.name = FONT_BODY
        p2.font.size = Pt(12.5)
        p2.font.color.rgb = C_MUTED
        p2.space_before = Pt(10)

    return slide_num + 1


def build_feature_slides(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    features = manifest.get("userPpt", {}).get("features", [])
    if not features:
        return slide_num

    name = manifest.get("project", {}).get("name", "Application")
    # Chunk 2 features per slide to avoid crowding/overflow
    for chunk_start in range(0, len(features), 2):
        chunk = features[chunk_start : chunk_start + 2]
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        title = "Panduan Fitur Utama" if lang == "id" else "Core Feature Guide"
        add_header(slide, f"04 / Features ({chunk_start + 1}-{chunk_start + len(chunk)})", title, slide_num, name)

        cols = len(chunk)
        gap = 0.4
        card_w = (11.933 - gap * (cols - 1)) / cols
        for idx, feat in enumerate(chunk):
            left = 0.7 + idx * (card_w + gap)
            add_card(slide, left, 1.5, card_w, 5.1)

            # Accent top strip inside card
            strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(1.5), Inches(card_w), Inches(0.08))
            strip.fill.solid()
            strip.fill.fore_color.rgb = C_ACCENT
            strip.line.fill.background()

            tb = slide.shapes.add_textbox(Inches(left + 0.32), Inches(1.78), Inches(card_w - 0.64), Inches(4.55))
            tf = tb.text_frame
            tf.word_wrap = True

            p_title = tf.paragraphs[0]
            p_title.text = pick_text(feat.get("title", "Feature"), lang)
            p_title.font.name = FONT_HEAD
            p_title.font.size = Pt(18)
            p_title.font.color.rgb = C_TEXT

            p_sum = tf.add_paragraph()
            p_sum.text = pick_text(feat.get("summary", ""), lang)
            p_sum.font.name = FONT_BODY
            p_sum.font.size = Pt(13)
            p_sum.font.color.rgb = C_MUTED
            p_sum.space_before = Pt(8)

            steps_hdr = tf.add_paragraph()
            steps_hdr.text = "Cara Menggunakan:" if lang == "id" else "How to Use:"
            steps_hdr.font.name = FONT_HEAD
            steps_hdr.font.size = Pt(12)
            steps_hdr.font.color.rgb = C_ACCENT
            steps_hdr.space_before = Pt(16)

            for s_idx, step_txt in enumerate(feat.get("steps", [])[:6], start=1):
                p_s = tf.add_paragraph()
                p_s.text = f"{s_idx}. {pick_text(step_txt, lang)}"
                p_s.font.name = FONT_BODY
                p_s.font.size = Pt(12.5)
                p_s.font.color.rgb = C_TEXT
                p_s.space_before = Pt(6)

        slide_num += 1
    return slide_num


def build_troubleshooting_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    items = manifest.get("userPpt", {}).get("troubleshooting", [])
    faqs = manifest.get("userPpt", {}).get("faq", [])

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Penanganan Error, Bantuan & FAQ" if lang == "id" else "Error Handling, Support & FAQ"
    add_header(slide, "05 / Support & FAQ", title, slide_num, name)

    # Left card: Troubleshooting & Error Reference ID guidance
    add_card(slide, 0.7, 1.5, 5.8, 5.1, fill_color=C_AMBER_SOFT, border_color=C_AMBER)
    tb_l = slide.shapes.add_textbox(Inches(1.0), Inches(1.75), Inches(5.2), Inches(4.6))
    tf_l = tb_l.text_frame
    tf_l.word_wrap = True
    p_lh = tf_l.paragraphs[0]
    p_lh.text = "Jika Terjadi Kendala / Notifikasi Error" if lang == "id" else "When an Error Notification Appears"
    p_lh.font.name = FONT_HEAD
    p_lh.font.size = Pt(16)
    p_lh.font.color.rgb = C_AMBER

    if not items:
        items = [
            {
                "symptom": "Muncul pesan error dengan Kode Referensi (mis. ERR-92A4F)" if lang == "id" else "An error banner appears with a Reference Code (e.g., ERR-92A4F)",
                "action": "Catat atau screenshot kode referensi tersebut dan kirim ke tim IT/Support agar masalah langsung ditemukan di log server." if lang == "id" else "Copy or screenshot the Reference Code and send it to IT/Support so developers can trace it immediately.",
            }
        ]

    for it in items[:4]:
        ps = tf_l.add_paragraph()
        ps.text = f"• {pick_text(it.get('symptom', ''), lang)}"
        ps.font.name = FONT_HEAD
        ps.font.size = Pt(12.5)
        ps.font.color.rgb = C_TEXT
        ps.space_before = Pt(12)

        pa = tf_l.add_paragraph()
        pa.text = f"  → {pick_text(it.get('action', ''), lang)}"
        pa.font.name = FONT_BODY
        pa.font.size = Pt(12)
        pa.font.color.rgb = C_MUTED
        pa.space_before = Pt(3)

    # Right card: FAQ
    add_card(slide, 6.833, 1.5, 5.8, 5.1)
    tb_r = slide.shapes.add_textbox(Inches(7.133), Inches(1.75), Inches(5.2), Inches(4.6))
    tf_r = tb_r.text_frame
    tf_r.word_wrap = True
    p_rh = tf_r.paragraphs[0]
    p_rh.text = "Pertanyaan yang Sering Diajukan (FAQ)" if lang == "id" else "Frequently Asked Questions"
    p_rh.font.name = FONT_HEAD
    p_rh.font.size = Pt(16)
    p_rh.font.color.rgb = C_ACCENT

    for faq in faqs[:4]:
        pq = tf_r.add_paragraph()
        pq.text = f"Q: {pick_text(faq.get('q', ''), lang)}"
        pq.font.name = FONT_HEAD
        pq.font.size = Pt(12.5)
        pq.font.color.rgb = C_TEXT
        pq.space_before = Pt(12)

        pa = tf_r.add_paragraph()
        pa.text = f"A: {pick_text(faq.get('a', ''), lang)}"
        pa.font.name = FONT_BODY
        pa.font.size = Pt(12)
        pa.font.color.rgb = C_MUTED
        pa.space_before = Pt(3)

    return slide_num + 1


def generate_ppt(manifest: dict[str, Any], out_path: Path) -> int:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    lang = manifest.get("userPpt", {}).get("language", "id")
    build_cover_slide(prs, manifest, lang)
    slide_num = 2
    slide_num = build_overview_slide(prs, manifest, slide_num, lang)
    slide_num = build_roles_slide(prs, manifest, slide_num, lang)
    slide_num = build_journey_slide(prs, manifest, slide_num, lang)
    slide_num = build_feature_slides(prs, manifest, slide_num, lang)
    slide_num = build_troubleshooting_slide(prs, manifest, slide_num, lang)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    return len(prs.slides)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate User Guide PowerPoint (.pptx) from docs manifest.")
    parser.add_argument("--manifest", required=True, help="Path to .docs-manifest.json")
    parser.add_argument("--out", required=True, help="Output .pptx file path")
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    if not manifest_path.exists():
        raise SystemExit(f"Error: manifest not found: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_path = Path(args.out).resolve()
    slide_count = generate_ppt(manifest, out_path)
    print(f"Generated User Guide PPT ({slide_count} slides) -> {out_path}")


if __name__ == "__main__":
    main()
