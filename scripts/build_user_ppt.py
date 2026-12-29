#!/usr/bin/env python3
"""
Executive User Guide & Handover PowerPoint (.pptx) Generator (v2.0 — Anti-AI-Slop).

Editorial Swiss/Executive design:
- Warm Alabaster canvas (#FAF8F5), Charcoal Ink (#14171A), Calm Petrol accent (#0E5A64)
- Zero eyebrow kickers, zero neon top strips, zero repetitive rounded card grids
- Asymmetric layout variety across slides (Split Cover with Hero Screenshot,
  Thesis + Hairline List Overview, Clean Borderless-Vertical Role Matrix,
  Horizontal Architectural Timeline, Split Feature + Real Screenshot Spotlights,
  2-Up Mobile Showcase, Executive Governance & Scope Readiness slide, Support & FAQ)
- Supports BOTH non-technical end-users (real screens + plain step-by-step) and
  professional stakeholders (governance controls, anti-fraud rules, scope & boundaries).

Security guarantees:
- Strictly pinned `python-pptx==1.0.2` + `pillow==13.0.0` via requirements.txt.
- 100% offline: rejects remote URLs and enforces strict path-containment for screenshots.

Run:
  uv run --with-requirements requirements.txt python build_user_ppt.py \
      --manifest docs/.docs-manifest.json --out docs/user-guide.pptx
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# Cohesive Editorial Executive Palette (matches BRD PDF v2.0 & Dev Docs v2.0)
C_BG = RGBColor(250, 248, 245)         # #FAF8F5 Warm Alabaster Paper
C_SURFACE = RGBColor(255, 255, 255)    # #FFFFFF Crisp Surface
C_SAND = RGBColor(241, 237, 230)       # #F1EDE6 Warm Sand Tint
C_INK = RGBColor(20, 23, 26)           # #14171A Architectural Charcoal Ink
C_INK_2 = RGBColor(82, 87, 92)         # #52575C Warm Stone Secondary
C_INK_3 = RGBColor(125, 130, 136)      # #7D8288 Quiet Caption
C_RULE = RGBColor(221, 215, 206)       # #DDD7CE Hairline Rule
C_PETROL = RGBColor(14, 90, 100)       # #0E5A64 Calm Editorial Petrol
C_PETROL_SOFT = RGBColor(230, 242, 244)# #E6F2F4 Soft Petrol Tint
C_WARN = RGBColor(146, 64, 14)         # #92400E Muted Ochre
C_WARN_SOFT = RGBColor(254, 249, 235)  # #FEF9EB Soft Parchment Callout
C_FOREST = RGBColor(22, 101, 52)       # #166534 Forest Green
C_BRICK = RGBColor(153, 27, 27)        # #991B1B Muted Brick Red
C_WHITE = RGBColor(255, 255, 255)

FONT_HEAD = "Segoe UI Semibold"
FONT_BODY = "Segoe UI"
ALLOWED_IMG_EXTS = {".png", ".jpg", ".jpeg"}


def pick_text(val: Any, lang: str = "id") -> str:
    if isinstance(val, dict):
        return str(val.get(lang) or val.get("id") or val.get("en") or "")
    if isinstance(val, list):
        return ", ".join(str(x) for x in val)
    return str(val or "")


def resolve_safe_image(raw_ref: str | None, docs_dir: Path, project_root: Path) -> Path | None:
    if not raw_ref:
        return None
    ref = str(raw_ref).strip().strip('"').strip("'")
    if not ref or re.match(r"^[a-zA-Z]+://", ref):
        return None
    for anchor in (docs_dir, project_root):
        cand = (anchor / ref).resolve()
        if cand.suffix.lower() not in ALLOWED_IMG_EXTS or not cand.is_file():
            continue
        try:
            cand.relative_to(project_root.resolve())
            return cand
        except ValueError:
            continue
    return None


def get_image_size(path: Path) -> tuple[int, int] | None:
    try:
        with Image.open(path) as im:
            w, h = im.size
            if w > 0 and h > 0:
                return w, h
    except OSError:
        return None
    return None


def set_bg(slide: Any, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rule(slide: Any, left: float, top: float, width: float, height: float = 0.014, color: RGBColor = C_RULE) -> Any:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()
    bar.shadow.inherit = False
    return bar


def add_box(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor,
    border_color: RGBColor | None = None,
    border_pt: float = 0.75,
) -> Any:
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    rect.fill.solid()
    rect.fill.fore_color.rgb = fill_color
    if border_color is not None:
        rect.line.color.rgb = border_color
        rect.line.width = Pt(border_pt)
    else:
        rect.line.fill.background()
    rect.shadow.inherit = False
    return rect


def add_framed_picture(
    slide: Any,
    img_path: Path,
    box_left: float,
    box_top: float,
    box_w: float,
    box_h: float,
    caption: str = "",
) -> bool:
    dims = get_image_size(img_path)
    if not dims:
        return False
    px_w, px_h = dims
    aspect = px_w / px_h

    cap_h = 0.34 if caption else 0.0
    avail_h = max(0.5, box_h - cap_h)
    pad = 0.06
    max_w = box_w - pad * 2
    max_h = avail_h - pad * 2

    draw_w = max_w
    draw_h = draw_w / aspect
    if draw_h > max_h:
        draw_h = max_h
        draw_w = draw_h * aspect

    img_x = box_left + (box_w - draw_w) / 2.0
    img_y = box_top + (avail_h - draw_h) / 2.0

    # Crisp 1px architectural frame around actual image (no heavy drop shadow, no bloated card)
    add_box(slide, img_x - 0.04, img_y - 0.04, draw_w + 0.08, draw_h + 0.08, C_SURFACE, C_RULE, 0.85)
    slide.shapes.add_picture(str(img_path), Inches(img_x), Inches(img_y), width=Inches(draw_w), height=Inches(draw_h))

    if caption:
        tb = slide.shapes.add_textbox(Inches(box_left), Inches(img_y + draw_h + 0.08), Inches(box_w), Inches(0.28))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = caption
        p.font.name = FONT_BODY
        p.font.size = Pt(10)
        p.font.color.rgb = C_INK_3
    return True


def add_editorial_header(slide: Any, title: str, subtitle: str, slide_num: int, project_name: str) -> None:
    """Clean editorial slide header: ZERO eyebrow kicker, ZERO neon stripe, crisp hairline rule."""
    set_bg(slide, C_BG)

    tb_t = slide.shapes.add_textbox(Inches(0.75), Inches(0.45), Inches(11.8), Inches(0.55))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    p_t = tf_t.paragraphs[0]
    p_t.text = title
    p_t.font.name = FONT_HEAD
    p_t.font.size = Pt(26)
    p_t.font.color.rgb = C_INK

    if subtitle:
        tb_s = slide.shapes.add_textbox(Inches(0.75), Inches(1.02), Inches(11.4), Inches(0.36))
        tf_s = tb_s.text_frame
        tf_s.word_wrap = True
        p_s = tf_s.paragraphs[0]
        p_s.text = subtitle
        p_s.font.name = FONT_BODY
        p_s.font.size = Pt(12.5)
        p_s.font.color.rgb = C_INK_2

    rule_y = 1.44 if subtitle else 1.12
    add_rule(slide, 0.75, rule_y, 11.83, 0.015, C_RULE)

    # Quiet footer
    add_rule(slide, 0.75, 6.94, 11.83, 0.012, C_RULE)
    tb_f = slide.shapes.add_textbox(Inches(0.75), Inches(7.02), Inches(9.5), Inches(0.28))
    p_f = tb_f.text_frame.paragraphs[0]
    p_f.text = project_name
    p_f.font.name = FONT_BODY
    p_f.font.size = Pt(9.5)
    p_f.font.color.rgb = C_INK_3

    tb_n = slide.shapes.add_textbox(Inches(11.5), Inches(7.02), Inches(1.08), Inches(0.28))
    p_n = tb_n.text_frame.paragraphs[0]
    p_n.alignment = PP_ALIGN.RIGHT
    p_n.text = str(slide_num)
    p_n.font.name = FONT_HEAD
    p_n.font.size = Pt(9.5)
    p_n.font.color.rgb = C_INK_3


def discover_fallback_screenshots(docs_dir: Path, project_root: Path) -> tuple[list[Path], list[Path]]:
    shots_dir = docs_dir / "screenshots"
    if not shots_dir.exists() or not shots_dir.is_dir():
        return [], []
    landscape: list[Path] = []
    portrait: list[Path] = []
    for p in sorted(shots_dir.iterdir()):
        if not p.is_file() or p.suffix.lower() not in ALLOWED_IMG_EXTS:
            continue
        resolved = p.resolve()
        try:
            resolved.relative_to(project_root.resolve())
        except ValueError:
            continue
        dims = get_image_size(resolved)
        if not dims:
            continue
        if dims[1] > dims[0] * 1.1:
            portrait.append(resolved)
        else:
            landscape.append(resolved)
    return landscape, portrait


def build_cover_slide(
    prs: Presentation,
    manifest: dict[str, Any],
    lang: str,
    docs_dir: Path,
    project_root: Path,
    fallback_landscape: list[Path],
) -> None:
    """Editorial asymmetric split cover on Warm Alabaster paper with Hero App Screenshot."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_BG)

    project = manifest.get("project", {})
    ppt_cfg = manifest.get("userPpt", {})
    name = project.get("name", "Application")
    version = project.get("version", "1.0.0")
    gen_date = project.get("generatedAt", "")
    tagline = pick_text(project.get("tagline", ""), lang)
    subtitle = ppt_cfg.get("subtitle") or ("Panduan Pengguna & Ringkasan Produk" if lang == "id" else "User Guide & Product Overview")
    audience = ppt_cfg.get("audience") or "Users & Stakeholders"

    hero_img = resolve_safe_image(ppt_cfg.get("heroScreenshot"), docs_dir, project_root)
    if not hero_img and fallback_landscape:
        # Prefer dashboard/summary or approval screen as hero
        preferred = [p for p in fallback_landscape if any(k in p.stem.lower() for k in ("ringkasan", "dashboard", "persetujuan", "home"))]
        hero_img = preferred[0] if preferred else fallback_landscape[0]

    # Left Editorial Column
    left_w = 5.45 if hero_img else 11.4
    add_rule(slide, 0.75, 1.05, 0.85, 0.045, C_PETROL)

    tb_title = slide.shapes.add_textbox(Inches(0.75), Inches(1.32), Inches(left_w), Inches(1.45))
    tf_t = tb_title.text_frame
    tf_t.word_wrap = True
    p_t = tf_t.paragraphs[0]
    p_t.text = name
    p_t.font.name = FONT_HEAD
    p_t.font.size = Pt(40 if hero_img else 44)
    p_t.font.color.rgb = C_INK

    tb_sub = slide.shapes.add_textbox(Inches(0.75), Inches(2.55), Inches(left_w), Inches(0.65))
    tf_s = tb_sub.text_frame
    tf_s.word_wrap = True
    p_s = tf_s.paragraphs[0]
    p_s.text = subtitle
    p_s.font.name = FONT_HEAD
    p_s.font.size = Pt(18)
    p_s.font.color.rgb = C_PETROL

    if tagline:
        tb_tag = slide.shapes.add_textbox(Inches(0.75), Inches(3.25), Inches(left_w), Inches(1.6))
        tf_tag = tb_tag.text_frame
        tf_tag.word_wrap = True
        p_tag = tf_tag.paragraphs[0]
        p_tag.text = tagline
        p_tag.font.name = FONT_BODY
        p_tag.font.size = Pt(14.5)
        p_tag.font.color.rgb = C_INK_2

    # Quiet metadata block anchored at bottom-left
    add_rule(slide, 0.75, 5.55, left_w, 0.014, C_RULE)
    tb_m = slide.shapes.add_textbox(Inches(0.75), Inches(5.72), Inches(left_w), Inches(1.25))
    tf_m = tb_m.text_frame
    tf_m.word_wrap = True
    meta_lines = [
        (("Audiens: " if lang == "id" else "Audience: ") + str(audience)),
        f"Versi v{version}  ·  {gen_date or 'Latest'}" if lang == "id" else f"Version v{version}  ·  {gen_date or 'Latest'}",
    ]
    for i, line in enumerate(meta_lines):
        pm = tf_m.paragraphs[0] if i == 0 else tf_m.add_paragraph()
        pm.text = line
        pm.font.name = FONT_BODY
        pm.font.size = Pt(11)
        pm.font.color.rgb = C_INK_3
        pm.space_before = Pt(4 if i > 0 else 0)

    # Right Hero Product Preview
    if hero_img:
        add_box(slide, 6.45, 0.6, 6.3, 6.3, C_SAND)
        add_framed_picture(slide, hero_img, 6.72, 1.15, 5.76, 5.2, caption="")


def build_overview_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    """Asymmetric 1/3 Thesis + 2/3 Hairline-Separated Value Points (Zero 2x2 card grid!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Ringkasan Produk & Nilai Utama" if lang == "id" else "Product Overview & Core Value"
    sub = "Mengapa aplikasi ini dibuat dan manfaat utamanya bagi pengguna serta manajemen." if lang == "id" else "What this product solves for everyday users and leadership."
    add_editorial_header(slide, title, sub, slide_num, name)

    tagline = pick_text(manifest.get("project", {}).get("tagline", ""), lang)
    overview = manifest.get("userPpt", {}).get("overview", [])[:4]
    if not overview:
        overview = [tagline or "Application overview."]

    # Left column: Calm Petrol Thesis Panel
    add_box(slide, 0.75, 1.75, 3.85, 4.85, C_PETROL)
    tb_l = slide.shapes.add_textbox(Inches(1.08), Inches(2.15), Inches(3.2), Inches(4.1))
    tf_l = tb_l.text_frame
    tf_l.word_wrap = True
    p_lh = tf_l.paragraphs[0]
    p_lh.text = name
    p_lh.font.name = FONT_HEAD
    p_lh.font.size = Pt(22)
    p_lh.font.color.rgb = C_WHITE

    p_lt = tf_l.add_paragraph()
    p_lt.text = tagline or pick_text(overview[0], lang)
    p_lt.font.name = FONT_BODY
    p_lt.font.size = Pt(14)
    p_lt.font.color.rgb = RGBColor(219, 237, 240)
    p_lt.space_before = Pt(16)

    # Right column: Clean horizontal-ruled rows (no rounded cards)
    right_x = 5.05
    right_w = 7.53
    row_h = 4.85 / max(1, len(overview))
    for i, item in enumerate(overview):
        y = 1.75 + i * row_h
        if i > 0:
            add_rule(slide, right_x, y, right_w, 0.012, C_RULE)

        tb_num = slide.shapes.add_textbox(Inches(right_x), Inches(y + 0.16), Inches(0.65), Inches(0.5))
        p_num = tb_num.text_frame.paragraphs[0]
        p_num.text = f"0{i + 1}"
        p_num.font.name = FONT_HEAD
        p_num.font.size = Pt(17)
        p_num.font.color.rgb = C_PETROL

        tb_txt = slide.shapes.add_textbox(Inches(right_x + 0.72), Inches(y + 0.14), Inches(right_w - 0.75), Inches(row_h - 0.24))
        tf_txt = tb_txt.text_frame
        tf_txt.word_wrap = True
        p_txt = tf_txt.paragraphs[0]
        p_txt.text = pick_text(item, lang)
        p_txt.font.name = FONT_BODY
        p_txt.font.size = Pt(14.5)
        p_txt.font.color.rgb = C_INK

    return slide_num + 1


def build_roles_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    """Clean editorial roles table showing Role, Responsibilities, and Key Access Boundary."""
    roles = manifest.get("userPpt", {}).get("roles", [])
    if not roles:
        return slide_num

    # Enrich with boundary summary from brdVisualGuide if available
    vis_by_role: dict[str, str] = {}
    for rm in (manifest.get("brdVisualGuide") or {}).get("roleAccessMatrix") or []:
        rname = pick_text(rm.get("role", ""), lang).lower()
        hid = rm.get("hiddenRestricted")
        if isinstance(hid, list) and hid:
            vis_by_role[rname] = str(hid[0])
        elif isinstance(hid, str) and hid:
            vis_by_role[rname] = hid

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Peran Pengguna & Batasan Hak Akses" if lang == "id" else "User Roles & Access Boundaries"
    sub = "Setiap peran hanya melihat menu dan data sesuai wewenangnya; batasan dijaga langsung oleh server." if lang == "id" else "Each role sees only authorized screens and data; boundaries are enforced server-side."
    add_editorial_header(slide, title, sub, slide_num, name)

    has_boundaries = any(
        r.get("boundary") or any(pick_text(r.get("name", ""), lang).lower() in k for k in vis_by_role)
        for r in roles
    )
    cols = 3 if has_boundaries else 2
    rows = min(len(roles), 7) + 1
    table_shape = slide.shapes.add_table(rows, cols, Inches(0.75), Inches(1.72), Inches(11.83), Inches(min(4.95, 0.72 * rows)))
    table = table_shape.table
    if cols == 3:
        table.columns[0].width = Inches(2.15)
        table.columns[1].width = Inches(5.35)
        table.columns[2].width = Inches(4.33)
        headers = (
            ("Peran", "Wewenang & Tugas Utama", "Batasan Utama (Ditolak Server)")
            if lang == "id"
            else ("Role", "Primary Responsibilities", "Key Boundary (Server-Blocked)")
        )
    else:
        table.columns[0].width = Inches(2.8)
        table.columns[1].width = Inches(9.03)
        headers = ("Peran", "Hak Akses & Tanggung Jawab") if lang == "id" else ("Role", "Permissions & Responsibilities")

    for col_idx, h_text in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_SAND
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h_text
        p.font.name = FONT_HEAD
        p.font.size = Pt(12)
        p.font.color.rgb = C_INK

    for r_idx, role in enumerate(roles[:7], start=1):
        bg = C_SURFACE if r_idx % 2 == 1 else C_BG
        r_name = pick_text(role.get("name", ""), lang)
        r_perm = pick_text(role.get("permissions", ""), lang)
        r_bound = pick_text(role.get("boundary", ""), lang)
        if not r_bound and cols == 3:
            low_rn = r_name.lower()
            for k, v in vis_by_role.items():
                if low_rn in k or k in low_rn:
                    r_bound = v
                    break

        vals = [r_name, r_perm, r_bound] if cols == 3 else [r_name, r_perm]
        for c_idx, val in enumerate(vals):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val or "-"
            p.font.name = FONT_HEAD if c_idx == 0 else FONT_BODY
            p.font.size = Pt(11.5 if cols == 3 else 12.5)
            p.font.color.rgb = C_PETROL if c_idx == 0 else (C_BRICK if c_idx == 2 else C_INK_2)

    return slide_num + 1


def build_journey_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    """Horizontal architectural timeline (clean axis + step columns, ZERO 5-card grid!)."""
    journey = manifest.get("userPpt", {}).get("userJourney", [])
    if not journey:
        return slide_num

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Alur Kerja End-to-End" if lang == "id" else "End-to-End Workflow"
    sub = "Perjalanan proses dari awal pengajuan sampai selesai tercatat." if lang == "id" else "How work progresses smoothly from submission to completion."
    add_editorial_header(slide, title, sub, slide_num, name)

    steps = journey[:5]
    n = len(steps)
    col_w = 11.83 / n
    axis_y = 2.65

    # Continuous horizontal hairline timeline axis from center of first dot to center of last dot
    if n > 1:
        axis_start = 0.75 + 0.27
        axis_end = 0.75 + (n - 1) * col_w + 0.27
        add_rule(slide, axis_start, axis_y, axis_end - axis_start, 0.02, C_PETROL)

    for idx, st in enumerate(steps):
        x = 0.75 + idx * col_w
        cx = x + 0.12

        # Minimal solid node dot on timeline axis
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx), Inches(axis_y - 0.14), Inches(0.30), Inches(0.30))
        dot.fill.solid()
        dot.fill.fore_color.rgb = C_PETROL if idx < n - 1 else C_FOREST
        dot.line.color.rgb = C_BG
        dot.line.width = Pt(2)
        dot.shadow.inherit = False

        # Step ordinal above axis
        tb_ord = slide.shapes.add_textbox(Inches(cx), Inches(axis_y - 0.62), Inches(col_w - 0.25), Inches(0.38))
        p_o = tb_ord.text_frame.paragraphs[0]
        p_o.text = f"Tahap {idx + 1}" if lang == "id" else f"Stage {idx + 1}"
        p_o.font.name = FONT_HEAD
        p_o.font.size = Pt(11)
        p_o.font.color.rgb = C_PETROL if idx < n - 1 else C_FOREST

        # Step title & detail below axis
        tb = slide.shapes.add_textbox(Inches(cx), Inches(axis_y + 0.35), Inches(col_w - 0.28), Inches(3.25))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = pick_text(st.get("step", f"Step {idx + 1}"), lang)
        p1.font.name = FONT_HEAD
        p1.font.size = Pt(16)
        p1.font.color.rgb = C_INK

        p2 = tf.add_paragraph()
        p2.text = pick_text(st.get("detail", ""), lang)
        p2.font.name = FONT_BODY
        p2.font.size = Pt(12.5)
        p2.font.color.rgb = C_INK_2
        p2.space_before = Pt(10)

    return slide_num + 1


def match_feature_screenshot(
    feat: dict[str, Any],
    docs_dir: Path,
    project_root: Path,
    fallback_landscape: list[Path],
    used: set[Path],
    explicit_claimed: set[Path],
) -> Path | None:
    # 1. Explicit screenshot on feature object always wins
    explicit = resolve_safe_image(feat.get("screenshot"), docs_dir, project_root)
    if explicit:
        used.add(explicit)
        return explicit

    # 2. Only auto-match unused, unclaimed screenshots by strong title-to-filename stem match
    title_low = pick_text(feat.get("title", ""), "id").lower()
    stop_words = {"untuk", "yang", "dari", "pada", "dengan", "klaim", "cara", "saat", "atau", "mengelola", "mengatur"}
    keywords = [w for w in re.findall(r"[a-z]{4,}", title_low) if w not in stop_words]
    if not keywords:
        return None

    for p in fallback_landscape:
        if p in used or p in explicit_claimed:
            continue
        stem = p.stem.lower()
        if any(k in stem for k in keywords):
            used.add(p)
            return p

    return None


def build_feature_slides(
    prs: Presentation,
    manifest: dict[str, Any],
    slide_num: int,
    lang: str,
    docs_dir: Path,
    project_root: Path,
    fallback_landscape: list[Path],
) -> int:
    """Visual Split Spotlights for screenshot-backed features + Clean 2-Column Editorial Guide for text features."""
    features = manifest.get("userPpt", {}).get("features", [])
    if not features:
        return slide_num

    name = manifest.get("project", {}).get("name", "Application")
    used_shots: set[Path] = set()
    explicit_claimed: set[Path] = set()
    for feat in features:
        ep = resolve_safe_image(feat.get("screenshot"), docs_dir, project_root)
        if ep:
            explicit_claimed.add(ep)

    with_shots: list[tuple[dict[str, Any], Path]] = []
    text_only: list[dict[str, Any]] = []

    for feat in features:
        shot = match_feature_screenshot(feat, docs_dir, project_root, fallback_landscape, used_shots, explicit_claimed)
        if shot:
            with_shots.append((feat, shot))
        else:
            text_only.append(feat)

    # 1. Dedicated Visual Spotlight Slides (44% steps on left, 56% crisp real screenshot on right)
    for feat, shot_path in with_shots:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        f_title = pick_text(feat.get("title", "Feature"), lang)
        f_sum = pick_text(feat.get("summary", ""), lang)
        add_editorial_header(slide, f_title, f_sum, slide_num, name)

        # Left text column
        tb = slide.shapes.add_textbox(Inches(0.75), Inches(1.75), Inches(4.65), Inches(4.85))
        tf = tb.text_frame
        tf.word_wrap = True
        p_h = tf.paragraphs[0]
        p_h.text = "Langkah Penggunaan" if lang == "id" else "How It Works"
        p_h.font.name = FONT_HEAD
        p_h.font.size = Pt(13)
        p_h.font.color.rgb = C_PETROL

        for s_idx, step_txt in enumerate(feat.get("steps", [])[:6], start=1):
            ps = tf.add_paragraph()
            ps.text = f"{s_idx}.  {pick_text(step_txt, lang)}"
            ps.font.name = FONT_BODY
            ps.font.size = Pt(13)
            ps.font.color.rgb = C_INK
            ps.space_before = Pt(11)

        # Right real screenshot canvas
        add_box(slide, 5.65, 1.72, 6.93, 4.92, C_SAND)
        add_framed_picture(slide, shot_path, 5.82, 1.88, 6.59, 4.6, caption=f_title)
        slide_num += 1

    # 2. Remaining text features paired cleanly with a thin vertical divider (NO rounded card boxes!)
    for chunk_start in range(0, len(text_only), 2):
        chunk = text_only[chunk_start : chunk_start + 2]
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        title = "Fitur Pendukung & Administrasi" if lang == "id" else "Supporting Features & Administration"
        sub = "Panduan singkat fitur operasional tambahan." if lang == "id" else "Quick operational steps for supporting capabilities."
        add_editorial_header(slide, title, sub, slide_num, name)

        if len(chunk) == 2:
            add_rule(slide, 6.66, 1.75, 0.014, 4.85, C_RULE)

        for idx, feat in enumerate(chunk):
            left = 0.75 if idx == 0 else 7.05
            col_w = 5.55 if len(chunk) == 2 else 11.4
            tb = slide.shapes.add_textbox(Inches(left), Inches(1.75), Inches(col_w), Inches(4.85))
            tf = tb.text_frame
            tf.word_wrap = True

            pt = tf.paragraphs[0]
            pt.text = pick_text(feat.get("title", "Feature"), lang)
            pt.font.name = FONT_HEAD
            pt.font.size = Pt(18)
            pt.font.color.rgb = C_INK

            ps = tf.add_paragraph()
            ps.text = pick_text(feat.get("summary", ""), lang)
            ps.font.name = FONT_BODY
            ps.font.size = Pt(12.5)
            ps.font.color.rgb = C_INK_2
            ps.space_before = Pt(6)

            ph = tf.add_paragraph()
            ph.text = "Langkah:" if lang == "id" else "Steps:"
            ph.font.name = FONT_HEAD
            ph.font.size = Pt(12)
            ph.font.color.rgb = C_PETROL
            ph.space_before = Pt(16)

            for s_idx, step_txt in enumerate(feat.get("steps", [])[:6], start=1):
                pst = tf.add_paragraph()
                pst.text = f"{s_idx}.  {pick_text(step_txt, lang)}"
                pst.font.name = FONT_BODY
                pst.font.size = Pt(12.5)
                pst.font.color.rgb = C_INK
                pst.space_before = Pt(8)

        slide_num += 1

    return slide_num


def build_mobile_slide(
    prs: Presentation,
    manifest: dict[str, Any],
    slide_num: int,
    lang: str,
    fallback_portrait: list[Path],
) -> int:
    """Dedicated Responsive Mobile Showcase if portrait screenshots exist."""
    if not fallback_portrait:
        return slide_num

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Akses Responsif di Ponsel" if lang == "id" else "Responsive Mobile Experience"
    sub = "Pengguna dapat memantau status, memeriksa detail, dan mengambil tindakan langsung dari browser ponsel." if lang == "id" else "Track status, inspect details, and act directly from any mobile browser."
    add_editorial_header(slide, title, sub, slide_num, name)

    # Left summary column
    tb = slide.shapes.add_textbox(Inches(0.75), Inches(1.85), Inches(4.5), Inches(4.6))
    tf = tb.text_frame
    tf.word_wrap = True
    points = (
        [
            "Navigasi ringkas tanpa tabel yang terpotong di layar kecil.",
            "Status antrean, nominal, dan jalur persetujuan tetap terbaca jelas.",
            "Pembatasan hak akses antar peran tetap identik dengan versi desktop.",
            "Tidak perlu install aplikasi tambahan—cukup buka lewat browser.",
        ]
        if lang == "id"
        else [
            "Compact navigation with zero clipped tables on narrow screens.",
            "Queue status, amounts, and approval progress remain immediately scannable.",
            "Identical server-enforced role restrictions as desktop.",
            "No native install needed—runs directly in mobile browsers.",
        ]
    )
    for i, pt_txt in enumerate(points):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = f"—  {pt_txt}"
        p.font.name = FONT_BODY
        p.font.size = Pt(13.5)
        p.font.color.rgb = C_INK
        p.space_before = Pt(14 if i > 0 else 0)

    # Right 2-up portrait frames
    shots = fallback_portrait[:2]
    add_box(slide, 5.65, 1.72, 6.93, 4.92, C_SAND)
    if len(shots) == 2:
        add_framed_picture(slide, shots[0], 5.85, 1.88, 3.15, 4.6, caption=shots[0].stem.replace("-", " ").title())
        add_framed_picture(slide, shots[1], 9.22, 1.88, 3.15, 4.6, caption=shots[1].stem.replace("-", " ").title())
    else:
        add_framed_picture(slide, shots[0], 7.1, 1.88, 4.0, 4.6, caption=shots[0].stem.replace("-", " ").title())

    return slide_num + 1


def build_governance_scope_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    """Executive Slide for Professional Stakeholders: Business Governance, Security Controls & Scope Readiness."""
    ppt_cfg = manifest.get("userPpt", {})
    governance = ppt_cfg.get("governance") or []
    scope_notes = ppt_cfg.get("scopeAndBoundaries") or []

    # Auto-derive sensible executive points from manifest if not explicitly provided
    if not governance:
        for dec in (manifest.get("devDocs") or {}).get("businessDecisions", [])[:5]:
            governance.append(f"{pick_text(dec.get('topic', ''), lang)}: {pick_text(dec.get('decision', ''), lang)}")
    if not scope_notes:
        for r in (manifest.get("devDocs") or {}).get("bugRiskRadar", [])[:4]:
            if r.get("severity") in ("High", "Medium"):
                scope_notes.append(pick_text(r.get("title", ""), lang))

    if not governance and not scope_notes:
        return slide_num

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Tata Kelola, Kontrol Keamanan & Cakupan Rilis" if lang == "id" else "Governance, Security Controls & Release Scope"
    sub = "Ringkasan untuk manajemen & auditor: bagaimana aturan bisnis dijaga dan batasan versi saat ini." if lang == "id" else "Executive summary for leadership & auditors: enforced business controls and current boundaries."
    add_editorial_header(slide, title, sub, slide_num, name)

    # Vertical hairline separator
    add_rule(slide, 6.66, 1.75, 0.014, 4.85, C_RULE)

    # Left column: Enforced Governance & Controls
    tb_l = slide.shapes.add_textbox(Inches(0.75), Inches(1.75), Inches(5.6), Inches(4.85))
    tf_l = tb_l.text_frame
    tf_l.word_wrap = True
    p_lh = tf_l.paragraphs[0]
    p_lh.text = "Kontrol Bisnis & Keamanan Aktif" if lang == "id" else "Active Business & Security Controls"
    p_lh.font.name = FONT_HEAD
    p_lh.font.size = Pt(15)
    p_lh.font.color.rgb = C_PETROL

    for item in governance[:6]:
        p = tf_l.add_paragraph()
        p.text = f"•  {pick_text(item, lang)}"
        p.font.name = FONT_BODY
        p.font.size = Pt(12)
        p.font.color.rgb = C_INK
        p.space_before = Pt(10)

    # Right column: Scope & Readiness Boundaries
    tb_r = slide.shapes.add_textbox(Inches(7.0), Inches(1.75), Inches(5.58), Inches(4.85))
    tf_r = tb_r.text_frame
    tf_r.word_wrap = True
    p_rh = tf_r.paragraphs[0]
    p_rh.text = "Batasan Rilis Saat Ini & Kesiapan Produksi" if lang == "id" else "Current Release Boundaries & Production Readiness"
    p_rh.font.name = FONT_HEAD
    p_rh.font.size = Pt(15)
    p_rh.font.color.rgb = C_WARN

    for item in scope_notes[:6]:
        p = tf_r.add_paragraph()
        p.text = f"•  {pick_text(item, lang)}"
        p.font.name = FONT_BODY
        p.font.size = Pt(12)
        p.font.color.rgb = C_INK_2
        p.space_before = Pt(10)

    return slide_num + 1


def build_troubleshooting_slide(prs: Presentation, manifest: dict[str, Any], slide_num: int, lang: str) -> int:
    items = manifest.get("userPpt", {}).get("troubleshooting", [])
    faqs = manifest.get("userPpt", {}).get("faq", [])

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    name = manifest.get("project", {}).get("name", "Application")
    title = "Bantuan, Penanganan Gangguan & FAQ" if lang == "id" else "Support, Troubleshooting & FAQ"
    sub = "Langkah cepat saat menemukan pesan error dan jawaban atas pertanyaan paling umum." if lang == "id" else "Quick steps when encountering an error notification and common user questions."
    add_editorial_header(slide, title, sub, slide_num, name)

    # Left subtle parchment block for Support & Error Reference ID
    add_box(slide, 0.75, 1.75, 5.65, 4.88, C_WARN_SOFT, C_RULE, 0.75)
    tb_l = slide.shapes.add_textbox(Inches(1.05), Inches(1.98), Inches(5.05), Inches(4.45))
    tf_l = tb_l.text_frame
    tf_l.word_wrap = True
    p_lh = tf_l.paragraphs[0]
    p_lh.text = "Jika Muncul Notifikasi Gangguan" if lang == "id" else "When an Error Message Appears"
    p_lh.font.name = FONT_HEAD
    p_lh.font.size = Pt(14.5)
    p_lh.font.color.rgb = C_WARN

    if not items:
        items = [
            {
                "symptom": "Muncul pesan gangguan dengan Kode Referensi (mis. ERR-92A4F)" if lang == "id" else "An error banner appears with a Reference Code (e.g., ERR-92A4F)",
                "action": "Salin kode referensi tersebut dan kirim ke tim IT/Support agar penyebabnya langsung ditemukan." if lang == "id" else "Copy the Reference Code and share it with IT/Support for rapid tracing.",
            }
        ]

    for it in items[:4]:
        ps = tf_l.add_paragraph()
        ps.text = pick_text(it.get("symptom", ""), lang)
        ps.font.name = FONT_HEAD
        ps.font.size = Pt(11.5)
        ps.font.color.rgb = C_INK
        ps.space_before = Pt(12)

        pa = tf_l.add_paragraph()
        pa.text = f"→  {pick_text(it.get('action', ''), lang)}"
        pa.font.name = FONT_BODY
        pa.font.size = Pt(11.2)
        pa.font.color.rgb = C_INK_2
        pa.space_before = Pt(2)

    # Right open editorial column for FAQ (zero card box)
    tb_r = slide.shapes.add_textbox(Inches(6.85), Inches(1.78), Inches(5.73), Inches(4.85))
    tf_r = tb_r.text_frame
    tf_r.word_wrap = True
    p_rh = tf_r.paragraphs[0]
    p_rh.text = "Pertanyaan yang Sering Diajukan" if lang == "id" else "Frequently Asked Questions"
    p_rh.font.name = FONT_HEAD
    p_rh.font.size = Pt(14.5)
    p_rh.font.color.rgb = C_PETROL

    for faq in faqs[:4]:
        pq = tf_r.add_paragraph()
        pq.text = pick_text(faq.get("q", ""), lang)
        pq.font.name = FONT_HEAD
        pq.font.size = Pt(11.8)
        pq.font.color.rgb = C_INK
        pq.space_before = Pt(12)

        pa = tf_r.add_paragraph()
        pa.text = pick_text(faq.get("a", ""), lang)
        pa.font.name = FONT_BODY
        pa.font.size = Pt(11.5)
        pa.font.color.rgb = C_INK_2
        pa.space_before = Pt(2)

    return slide_num + 1


def generate_ppt(manifest: dict[str, Any], out_path: Path, docs_dir: Path, project_root: Path) -> int:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    lang = manifest.get("userPpt", {}).get("language", "id")
    fallback_landscape, fallback_portrait = discover_fallback_screenshots(docs_dir, project_root)

    build_cover_slide(prs, manifest, lang, docs_dir, project_root, fallback_landscape)
    slide_num = 2
    slide_num = build_overview_slide(prs, manifest, slide_num, lang)
    slide_num = build_roles_slide(prs, manifest, slide_num, lang)
    slide_num = build_journey_slide(prs, manifest, slide_num, lang)
    slide_num = build_feature_slides(prs, manifest, slide_num, lang, docs_dir, project_root, fallback_landscape)
    slide_num = build_mobile_slide(prs, manifest, slide_num, lang, fallback_portrait)
    slide_num = build_governance_scope_slide(prs, manifest, slide_num, lang)
    slide_num = build_troubleshooting_slide(prs, manifest, slide_num, lang)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    return len(prs.slides)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Anti-AI-Slop Executive User Guide PowerPoint (.pptx).")
    parser.add_argument("--manifest", required=True, help="Path to .docs-manifest.json")
    parser.add_argument("--out", required=True, help="Output .pptx file path")
    parser.add_argument("--root", default=None, help="Optional project root for resolving screenshot paths")
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    if not manifest_path.exists():
        raise SystemExit(f"Error: manifest not found: {manifest_path}")

    docs_dir = manifest_path.parent
    project_root = Path(args.root).resolve() if args.root else (docs_dir.parent if docs_dir.name.lower() == "docs" else docs_dir)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_path = Path(args.out).resolve()
    slide_count = generate_ppt(manifest, out_path, docs_dir, project_root)
    print(f"Generated Executive User Guide PPT v2.0 ({slide_count} slides) -> {out_path}")


if __name__ == "__main__":
    main()
