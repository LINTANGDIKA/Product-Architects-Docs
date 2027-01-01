#!/usr/bin/env python3
"""
Executive BRD PDF Generator for product-architect-docs (v2.3 — Full Enterprise Monograph).

Document Structure (Swiss Editorial Anti-AI-Slop):
  - Cover Page (Full A4 executive cover, app name only, quiet metadata footer)
  - Daftar Isi / Table of Contents (auto-computed exact page numbers + PDF bookmarks)
  - Bab 1: Latar Belakang (Background & Problem Statement)
  - Bab 2: Tujuan & Cakupan Proyek (Objectives, In/Out Scope, Non-Functional)
  - Bab 3: Peran Pengguna & Matriks Tampilan Saat Login (Summary + Shown vs Server-Blocked)
  - Bab 4: Diagram Alur Proses & Interaksi Sistem
      4.1 Flowchart Alur Proses Bisnis (Native PDF Vector Diagram + Explanations)
      4.2 Sequence Diagram Interaksi Peran & Sistem (Native PDF Vector Diagram + Explanations)
  - Bab 5: Alur Aplikasi & Panduan Fitur per Layar (End-to-End Annotated Screenshots)
  - Bab 6: Log Keputusan Bisnis & Aturan Tambahan (BRD Decisions & Governance)
  - Bab 7: Penutup & Lembar Pengesahan (Closing Summary, Boundaries & Corporate Sign-Off)

Note: ERD is intentionally excluded from BRD (belongs in blueprint.md / dev-docs.html).

Security guarantees:
- Strictly pinned `fpdf2==2.9.0` + `pillow==13.0.0` from requirements.txt.
- 100% offline: zero external CDN/API calls, rejects remote URLs, enforces strict
  project-root path containment for all embedded images.

Run:
  uv run --with-requirements requirements.txt python build_brd_pdf.py \
      --brd docs/brd-clarified.md --manifest docs/.docs-manifest.json --out docs/brd-final.pdf
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
from pathlib import Path
from typing import Any

from fpdf import FPDF
from fpdf.enums import TableBordersLayout
from fpdf.fonts import FontFace
from PIL import Image

# Cohesive Swiss Editorial Palette (matches User PPT v2.1 & Dev Docs v2.0)
C_INK = (20, 23, 26)             # #14171A Architectural Charcoal Ink
C_INK_2 = (75, 80, 86)           # #4B5056 Warm Stone Secondary
C_INK_3 = (122, 128, 134)        # #7A8086 Quiet Caption
C_SAND = (241, 237, 230)         # #F1EDE6 Warm Sand
C_PAPER_TINT = (250, 248, 245)   # #FAF8F5 Warm Alabaster
C_RULE = (221, 215, 206)         # #DDD7CE Hairline Rule
C_PETROL = (14, 90, 100)         # #0E5A64 Calm Editorial Petrol
C_PETROL_SOFT = (232, 244, 246)  # #E8F4F6 Soft Petrol Tint
C_SHOW = (22, 101, 52)           # #166534 Forest Green
C_SHOW_SOFT = (236, 250, 241)    # #ECFAF1 Soft Forest Tint
C_HIDE = (153, 27, 27)           # #991B1B Muted Brick Red
C_HIDE_SOFT = (253, 242, 242)    # #FDF2F2 Soft Brick Tint
C_WARN = (146, 64, 14)           # #92400E Muted Ochre
C_WHITE = (255, 255, 255)

ALLOWED_IMG_EXTS = {".png", ".jpg", ".jpeg"}

FONT_CANDIDATES = [
    (Path(r"C:\Windows\Fonts\segoeui.ttf"), Path(r"C:\Windows\Fonts\segoeuib.ttf")),
    (Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")),
    (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    (Path("/System/Library/Fonts/Supplemental/Arial.ttf"), Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")),
]

IMG_LINE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
BRD_TITLE_PREFIX_RE = re.compile(
    r"^(?:(?:final|locked|draft)\s+)?(?:brd|business\s+requirements?\s+document)(?:\s+(?:terkunci|final|draft))?\s*[:\-–—]\s*",
    re.IGNORECASE,
)
LEADING_NUM_RE = re.compile(r"^\d+(?:\.\d+)*\.?\s+")


def strip_md_inline(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    return text.strip()


def clean_app_title(raw_title: str) -> str:
    cleaned = BRD_TITLE_PREFIX_RE.sub("", strip_md_inline(raw_title)).strip()
    return cleaned or strip_md_inline(raw_title) or "Application"


def strip_heading_num(heading: str) -> str:
    return LEADING_NUM_RE.sub("", strip_md_inline(heading)).strip()


def sanitize_for_core_font(text: str) -> str:
    replacements = {
        "→": "->",
        "←": "<-",
        "≤": "<=",
        "≥": ">=",
        "–": "-",
        "—": "-",
        "•": "-",
        "·": "-",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def humanize_filename(stem: str) -> str:
    words = re.split(r"[-_\s]+", stem.strip())
    return " ".join(w.capitalize() for w in words if w) or "Application Screenshot"


def pick_text(val: Any, lang: str = "id") -> str:
    if isinstance(val, dict):
        return str(val.get(lang) or val.get("id") or val.get("en") or "")
    if isinstance(val, list):
        return ", ".join(str(x) for x in val)
    return str(val or "")


def pick_list(val: Any, lang: str = "id") -> list[str]:
    if isinstance(val, dict):
        val = val.get(lang) or val.get("id") or val.get("en") or []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    s = str(val or "").strip()
    return [s] if s else []


def resolve_safe_image(raw_ref: str, base_dir: Path, project_root: Path) -> Path | None:
    ref = str(raw_ref or "").strip().strip('"').strip("'")
    if not ref or re.match(r"^[a-zA-Z]+://", ref):
        return None
    for anchor in (base_dir, project_root):
        candidate = (anchor / ref).resolve()
        if candidate.suffix.lower() not in ALLOWED_IMG_EXTS or not candidate.is_file():
            continue
        try:
            candidate.relative_to(project_root.resolve())
            return candidate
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


def parse_markdown_sections(md_text: str) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse markdown into (title, preamble_blocks, list_of_h2_sections)."""
    lines = md_text.splitlines()
    title = "Application"
    preamble: list[dict[str, Any]] = []
    sections: list[dict[str, Any]] = []
    current_blocks = preamble
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

        if stripped.startswith("# ") and not stripped.startswith("## "):
            title = clean_app_title(stripped[2:])
            i += 1
            continue

        if stripped.startswith("## "):
            sec = {"heading": stripped[3:].strip(), "blocks": []}
            sections.append(sec)
            current_blocks = sec["blocks"]
            i += 1
            continue

        if stripped.startswith("### "):
            current_blocks.append({"type": "h3", "text": stripped[4:].strip()})
            i += 1
            continue

        m_img = IMG_LINE_RE.match(stripped)
        if m_img:
            current_blocks.append({"type": "image", "alt": m_img.group(1).strip(), "src": m_img.group(2).strip()})
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                while len(row_cells) < len(headers):
                    row_cells.append("")
                rows.append(row_cells[: len(headers)])
                i += 1
            current_blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue

        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            current_blocks.append({"type": "list", "items": items})
            continue

        para_lines = [stripped]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", "|", "- ", "* ", "!["))
        ):
            para_lines.append(lines[i].strip())
            i += 1
        current_blocks.append({"type": "paragraph", "text": " ".join(para_lines)})

    return title, preamble, sections


def classify_section(heading: str) -> str:
    low = strip_heading_num(heading).lower()
    if any(k in low for k in ("latar belakang", "background", "konteks", "masalah")):
        return "background"
    if any(k in low for k in ("tujuan", "objective", "goal")):
        return "objective"
    if any(k in low for k in ("cakupan", "scope", "fitur")):
        return "scope"
    if any(k in low for k in ("non-fungsional", "non-functional", "non fungsional")):
        return "non_functional"
    if any(k in low for k in ("peran", "role", "hak akses", "akses")):
        return "roles"
    if any(k in low for k in ("alur status", "status flow", "workflow")):
        return "status_flow"
    if any(k in low for k in ("tech stack", "teknologi", "arsitektur teknis")):
        return "tech_stack"
    if any(k in low for k in ("clarification", "decision", "keputusan", "aturan tambahan")):
        return "decisions"
    if any(k in low for k in ("penutup", "closing", "pengesahan", "kesimpulan")):
        return "closing"
    return "other"


def compute_col_widths(headers: list[str], rows: list[list[str]], total_w: float) -> tuple[float, ...]:
    n = max(1, len(headers))
    if n == 1:
        return (total_w,)

    weights: list[float] = []
    min_widths: list[float] = []
    for col in range(n):
        samples = [strip_md_inline(headers[col])]
        for r in rows[:30]:
            if col < len(r):
                samples.append(strip_md_inline(r[col]))
        lengths = [len(s) for s in samples]
        avg_len = sum(lengths) / len(lengths)
        max_len = max(lengths)
        longest_word = max((len(w) for s in samples for w in s.split()), default=4)

        is_id_col = headers[col].strip().lower() in ("no", "id", "#") and max_len <= 6
        if is_id_col:
            score = 5.0
            min_w = 13.0
        else:
            score = max(10.0, min(65.0, 0.55 * avg_len + 0.45 * max_len))
            min_w = max(22.0, min(36.0, longest_word * 2.15 + 5.5))
        weights.append(score)
        min_widths.append(min_w)

    sum_min = sum(min_widths)
    if sum_min >= total_w:
        scale = total_w / sum_min
        return tuple(mw * scale for mw in min_widths)

    rem = total_w - sum_min
    total_score = sum(weights)
    return tuple(min_widths[i] + rem * (weights[i] / total_score) for i in range(n))


class BrdPDF(FPDF):
    def __init__(self, doc_title: str, lang: str = "id") -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.doc_title = doc_title
        self.lang = lang
        self.unicode_font = False
        self.font_family_name = "Helvetica"
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 20, 18)

        for reg, bold in FONT_CANDIDATES:
            if reg.exists() and bold.exists():
                self.add_font("DocSans", "", str(reg))
                self.add_font("DocSans", "B", str(bold))
                self.font_family_name = "DocSans"
                self.unicode_font = True
                break

    def clean(self, text: str) -> str:
        s = strip_md_inline(text)
        return s if self.unicode_font else sanitize_for_core_font(s)

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_y(9)
        self.set_font(self.font_family_name, "", 8.2)
        self.set_text_color(*C_INK_3)
        self.cell(0, 5, self.clean(self.doc_title), align="L")
        self.set_draw_color(*C_RULE)
        self.set_line_width(0.2)
        self.line(18, 15, 192, 15)
        self.set_y(20)

    def footer(self) -> None:
        if self.page_no() == 1:
            return
        self.set_y(-13.5)
        self.set_draw_color(*C_RULE)
        self.set_line_width(0.2)
        self.line(18, self.get_y() - 1.5, 192, self.get_y() - 1.5)
        self.set_font(self.font_family_name, "", 8.2)
        self.set_text_color(*C_INK_3)
        self.cell(100, 5, "Business Requirements Document", align="L")
        self.cell(0, 5, f"{self.page_no()} / {{nb}}", align="R")

    def draw_chapter(self, text: str, usable_w: float = 174.0, new_page: bool = False) -> None:
        if new_page and self.get_y() > 26:
            self.add_page()
        elif self.get_y() > 240:
            self.add_page()
        if not new_page:
            self.ln(5.5)
        self.start_section(self.clean(text), level=0, strict=False)
        self.set_x(18)
        self.set_font(self.font_family_name, "B", 13.8)
        self.set_text_color(*C_INK)
        self.multi_cell(usable_w, 6.8, self.clean(text))
        rule_y = self.get_y() + 1.2
        self.set_draw_color(*C_INK)
        self.set_line_width(0.45)
        self.line(18, rule_y, 18 + usable_w, rule_y)
        self.set_y(rule_y + 3.8)

    def draw_subchapter(self, text: str, usable_w: float = 174.0, in_toc: bool = True) -> None:
        if self.get_y() > 248:
            self.add_page()
        self.ln(3.0)
        if in_toc:
            self.start_section(self.clean(text), level=1, strict=False)
        self.set_x(18)
        self.set_font(self.font_family_name, "B", 10.8)
        self.set_text_color(*C_PETROL)
        self.multi_cell(usable_w, 5.8, self.clean(text))
        self.ln(1.2)

    def draw_paragraph(self, text: str, usable_w: float = 174.0, muted: bool = False) -> None:
        self.set_x(18)
        self.set_font(self.font_family_name, "", 9.4)
        self.set_text_color(*(C_INK_3 if muted else C_INK_2))
        self.multi_cell(usable_w, 5.3, self.clean(text))
        self.ln(2.0)

    def draw_bullet_block(
        self,
        items: list[str],
        x: float,
        w: float,
        bullet: str = "•",
        font_size: float = 8.8,
        line_h: float = 4.6,
        numbered: bool = False,
    ) -> None:
        self.set_font(self.font_family_name, "", font_size)
        self.set_text_color(*C_INK_2)
        b_char = bullet if self.unicode_font else "-"
        for idx, item in enumerate(items, start=1):
            prefix = f"{idx}." if numbered else b_char
            self.set_x(x)
            self.multi_cell(w, line_h, self.clean(f"{prefix}  {item}"))
            self.ln(0.5)

    def draw_table_block(self, headers: list[str], rows: list[list[str]], usable_w: float = 174.0) -> None:
        col_w = compute_col_widths(headers, rows, usable_w)
        self.set_draw_color(*C_RULE)
        self.set_fill_color(*C_WHITE)
        self.set_line_width(0.22)
        self.set_font(self.font_family_name, "", 8.5)
        self.set_text_color(*C_INK_2)
        heading_style = FontFace(emphasis="BOLD", color=C_INK, fill_color=C_SAND)

        with self.table(
            col_widths=col_w,
            width=int(usable_w),
            borders_layout=TableBordersLayout.HORIZONTAL_LINES,
            headings_style=heading_style,
            cell_fill_color=C_PAPER_TINT,
            cell_fill_mode="EVEN_ROWS",
            line_height=5.0,
            padding=2.3,
            text_align="LEFT",
        ) as table:
            hdr_row = table.row()
            for h_text in headers:
                hdr_row.cell(self.clean(h_text))
            for r_cells in rows:
                row = table.row()
                for c_text in r_cells:
                    row.cell(self.clean(c_text))
        self.set_fill_color(*C_WHITE)
        self.ln(3.5)

    def render_blocks(
        self,
        blocks: list[dict[str, Any]],
        base_dir: Path,
        project_root: Path,
        embedded_images: set[Path],
        usable_w: float = 174.0,
    ) -> None:
        for blk in blocks:
            btype = blk["type"]
            if btype == "h3":
                self.draw_subchapter(blk["text"], usable_w, in_toc=False)
            elif btype == "image":
                resolved = resolve_safe_image(blk["src"], base_dir, project_root)
                if resolved:
                    caption = blk["alt"] or humanize_filename(resolved.stem)
                    self.draw_single_figure(resolved, caption, usable_w)
                    embedded_images.add(resolved)
            elif btype == "paragraph":
                self.draw_paragraph(blk["text"], usable_w)
            elif btype == "list":
                self.draw_bullet_block(blk["items"], 21.0, usable_w - 3.0, bullet="•", font_size=9.1, line_h=5.0)
                self.ln(1.5)
            elif btype == "table":
                self.draw_table_block(blk["headers"], blk["rows"], usable_w)

    def draw_single_figure(self, img_path: Path, caption: str, usable_w: float = 174.0, max_h: float = 90.0) -> None:
        dims = get_image_size(img_path)
        if not dims:
            return
        aspect = dims[0] / dims[1]
        draw_w = usable_w
        draw_h = draw_w / aspect
        if draw_h > max_h:
            draw_h = max_h
            draw_w = draw_h * aspect

        if self.get_y() + draw_h + 10.0 > 274:
            self.add_page()

        img_x = 18.0 + (usable_w - draw_w) / 2.0
        img_y = self.get_y() + 1.0
        self.image(str(img_path), x=img_x, y=img_y, w=draw_w, h=draw_h)
        self.set_draw_color(*C_RULE)
        self.set_line_width(0.3)
        self.rect(img_x, img_y, draw_w, draw_h, style="D")

        self.set_xy(18.0, img_y + draw_h + 1.8)
        self.set_font(self.font_family_name, "", 8.2)
        self.set_text_color(*C_INK_3)
        self.multi_cell(usable_w, 4.2, self.clean(caption), align="C")
        self.ln(3.0)

    def draw_portrait_pair(self, pair: list[tuple[Path, str]], usable_w: float = 174.0, max_h: float = 90.0) -> None:
        gap = 8.0
        col_w = (usable_w - gap) / 2.0
        computed: list[tuple[Path, str, float, float]] = []
        max_draw_h = 0.0
        for img_path, caption in pair:
            dims = get_image_size(img_path)
            if not dims:
                continue
            aspect = dims[0] / dims[1]
            dw = col_w
            dh = dw / aspect
            if dh > max_h:
                dh = max_h
                dw = dh * aspect
            max_draw_h = max(max_draw_h, dh)
            computed.append((img_path, caption, dw, dh))

        if not computed:
            return
        if self.get_y() + max_draw_h + 11.0 > 274:
            self.add_page()

        top_y = self.get_y() + 1.0
        for idx, (img_path, caption, dw, dh) in enumerate(computed):
            bx = 18.0 + idx * (col_w + gap)
            ix = bx + (col_w - dw) / 2.0
            iy = top_y + (max_draw_h - dh) / 2.0
            self.image(str(img_path), x=ix, y=iy, w=dw, h=dh)
            self.set_draw_color(*C_RULE)
            self.set_line_width(0.3)
            self.rect(ix, iy, dw, dh, style="D")

            self.set_xy(bx, top_y + max_draw_h + 1.8)
            self.set_font(self.font_family_name, "", 8.2)
            self.set_text_color(*C_INK_3)
            self.multi_cell(col_w, 4.2, self.clean(caption), align="C")

        self.set_y(top_y + max_draw_h + 8.5)

    def draw_arrowhead(self, tip_x: float, tip_y: float, direction: str, size: float = 2.0, color: tuple[int, int, int] = C_INK) -> None:
        self.set_fill_color(*color)
        self.set_draw_color(*color)
        if direction == "down":
            pts = [(tip_x, tip_y), (tip_x - size * 0.72, tip_y - size * 1.35), (tip_x + size * 0.72, tip_y - size * 1.35)]
        elif direction == "right":
            pts = [(tip_x, tip_y), (tip_x - size * 1.35, tip_y - size * 0.72), (tip_x - size * 1.35, tip_y + size * 0.72)]
        elif direction == "left":
            pts = [(tip_x, tip_y), (tip_x + size * 1.35, tip_y - size * 0.72), (tip_x + size * 1.35, tip_y + size * 0.72)]
        else:
            pts = [(tip_x, tip_y), (tip_x - size * 0.72, tip_y + size * 1.35), (tip_x + size * 0.72, tip_y + size * 1.35)]
        self.polygon(pts, style="F")
        self.set_fill_color(*C_WHITE)

    def draw_vector_flowchart(self, fc: dict[str, Any], usable_w: float = 174.0) -> None:
        """Draw crisp native PDF vector Business Process Flowchart with right-hand decision branches."""
        nodes = fc.get("nodes") or []
        if not nodes:
            return

        # Adaptive vertical rhythm so 7-9 node flowcharts stay compact with zero orphan pages
        compact = len(nodes) >= 7
        gap_y = 6.2 if compact else 8.2
        node_heights: list[float] = []
        for nd in nodes:
            ntype = str(nd.get("type", "process")).lower()
            if ntype in ("start", "end"):
                node_heights.append(9.2 if compact else 10.5)
            elif ntype == "decision":
                node_heights.append(17.5 if compact else 20.0)
            else:
                node_heights.append(12.6 if compact else 14.5)

        total_h = sum(node_heights) + gap_y * max(0, len(nodes) - 1) + 10.0
        if self.get_y() + total_h > 272:
            self.add_page()

        # Subtle gallery frame around the whole diagram
        frame_y = self.get_y()
        self.set_fill_color(*C_WHITE)
        self.set_draw_color(*C_RULE)
        self.set_line_width(0.28)
        self.rect(18, frame_y, usable_w, total_h, style="DF")

        # Coordinates: main vertical spine centered at x=64mm; right branch column at x=129..186.5mm
        cx = 64.0
        main_w = 82.0
        diam_w = 66.0 if compact else 68.0
        branch_x = 129.0
        branch_w = 57.5
        cur_y = frame_y + 5.0

        for idx, (nd, nh) in enumerate(zip(nodes, node_heights)):
            ntype = str(nd.get("type", "process")).lower()
            label = self.clean(pick_text(nd.get("label", ""), self.lang))
            actor = self.clean(pick_text(nd.get("actor", ""), self.lang))
            down_lbl = self.clean(pick_text(nd.get("nextLabel", ""), self.lang))
            branch = nd.get("branch")

            mid_y = cur_y + nh / 2.0
            right_edge = cx + main_w / 2.0

            if ntype in ("start", "end"):
                pill_w = 58.0
                px = cx - pill_w / 2.0
                fill = C_PETROL if ntype == "start" else C_SHOW
                self.set_fill_color(*fill)
                self.set_draw_color(*fill)
                self.rect(px, cur_y, pill_w, nh, style="DF", round_corners=True, corner_radius=nh / 2.0)
                self.set_xy(px + 2, cur_y + (nh - 4.8) / 2.0)
                self.set_font(self.font_family_name, "B", 8.5)
                self.set_text_color(*C_WHITE)
                self.cell(pill_w - 4, 4.8, label, align="C")
                right_edge = px + pill_w

            elif ntype == "decision":
                pts = [
                    (cx, cur_y),
                    (cx + diam_w / 2.0, mid_y),
                    (cx, cur_y + nh),
                    (cx - diam_w / 2.0, mid_y),
                ]
                self.set_fill_color(*C_SAND)
                self.set_draw_color(*C_PETROL)
                self.set_line_width(0.45)
                self.polygon(pts, style="DF")
                self.set_xy(cx - diam_w * 0.34, mid_y - 2.4)
                self.set_font(self.font_family_name, "B", 8.1)
                self.set_text_color(*C_INK)
                self.multi_cell(diam_w * 0.68, 4.2, label, align="C")
                right_edge = cx + diam_w / 2.0

            else:
                px = cx - main_w / 2.0
                self.set_fill_color(*C_PAPER_TINT)
                self.set_draw_color(*C_INK)
                self.set_line_width(0.32)
                self.rect(px, cur_y, main_w, nh, style="DF", round_corners=True, corner_radius=1.8)
                if actor:
                    self.set_xy(px + 2.5, cur_y + (1.6 if compact else 2.0))
                    self.set_font(self.font_family_name, "B", 8.4)
                    self.set_text_color(*C_INK)
                    self.cell(main_w - 5, 4.5, label, align="C")
                    self.set_xy(px + 2.5, cur_y + (6.4 if compact else 7.4))
                    self.set_font(self.font_family_name, "", 7.3)
                    self.set_text_color(*C_PETROL)
                    self.cell(main_w - 5, 4.2, actor, align="C")
                else:
                    self.set_xy(px + 2.5, cur_y + (nh - 4.8) / 2.0)
                    self.set_font(self.font_family_name, "B", 8.4)
                    self.set_text_color(*C_INK)
                    self.cell(main_w - 5, 4.8, label, align="C")

            # Optional side branch arrow + box on the right
            if isinstance(branch, dict) and branch.get("target"):
                b_lbl = self.clean(pick_text(branch.get("label", ""), self.lang))
                b_tgt = self.clean(pick_text(branch.get("target", ""), self.lang))
                b_tone = str(branch.get("tone", "neutral")).lower()
                b_fill = C_HIDE_SOFT if b_tone == "danger" else (C_PETROL_SOFT if b_tone == "accent" else C_SAND)
                b_border = C_HIDE if b_tone == "danger" else (C_PETROL if b_tone == "accent" else C_INK_3)
                b_text_c = C_HIDE if b_tone == "danger" else (C_PETROL if b_tone == "accent" else C_INK)

                self.set_draw_color(*b_border)
                self.set_line_width(0.32)
                self.line(right_edge, mid_y, branch_x - 1.5, mid_y)
                self.draw_arrowhead(branch_x, mid_y, "right", size=1.8, color=b_border)

                if b_lbl:
                    lbl_w = branch_x - right_edge - 2.5
                    self.set_xy(right_edge + 1.0, mid_y - 4.4)
                    self.set_font(self.font_family_name, "B", 7.0)
                    self.set_text_color(*b_text_c)
                    self.cell(lbl_w, 3.8, b_lbl, align="C")

                b_h = 10.6 if compact else 12.2
                b_y = mid_y - b_h / 2.0
                self.set_fill_color(*b_fill)
                self.set_draw_color(*b_border)
                self.set_line_width(0.3)
                self.rect(branch_x, b_y, branch_w, b_h, style="DF", round_corners=True, corner_radius=1.8)
                self.set_xy(branch_x + 2.0, b_y + (b_h - 4.0) / 2.0 if len(b_tgt) <= 28 else b_y + 1.4)
                self.set_font(self.font_family_name, "B", 7.6)
                self.set_text_color(*b_text_c)
                self.multi_cell(branch_w - 4.0, 3.8, b_tgt, align="C")

            # Downward arrow to next node
            if idx < len(nodes) - 1:
                y1 = cur_y + nh
                y2 = y1 + gap_y
                self.set_draw_color(*C_INK)
                self.set_line_width(0.35)
                self.line(cx, y1, cx, y2 - 1.4)
                self.draw_arrowhead(cx, y2, "down", size=1.8, color=C_INK)
                if down_lbl:
                    self.set_xy(cx + 2.5, y1 + (gap_y - 4.0) / 2.0)
                    self.set_font(self.font_family_name, "B", 7.2)
                    self.set_text_color(*C_SHOW)
                    self.cell(42, 4.0, down_lbl, align="L")

            cur_y += nh + gap_y

        self.set_fill_color(*C_WHITE)
        self.set_y(frame_y + total_h + 2.5)
        cap = self.clean(pick_text(fc.get("caption", ""), self.lang))
        if cap:
            self.set_x(18)
            self.set_font(self.font_family_name, "", 8.2)
            self.set_text_color(*C_INK_3)
            self.multi_cell(usable_w, 4.2, cap, align="C")
            self.ln(2.5)

    def draw_vector_sequence(self, seq: dict[str, Any], usable_w: float = 174.0) -> None:
        """Draw crisp native PDF vector Business Sequence Diagram with dashed lifelines & clean halos."""
        actors = [self.clean(str(a)) for a in (seq.get("actors") or [])][:6]
        messages = seq.get("messages") or []
        if len(actors) < 2 or not messages:
            return

        n = len(actors)
        header_h = 9.5
        row_h = 11.2
        top_pad = 6.0
        bot_pad = 6.0
        total_h = top_pad + header_h + 6.0 + len(messages) * row_h + 5.0 + header_h + bot_pad

        if self.get_y() + total_h > 272:
            self.add_page()

        frame_y = self.get_y()
        self.set_fill_color(*C_WHITE)
        self.set_draw_color(*C_RULE)
        self.set_line_width(0.28)
        self.rect(18, frame_y, usable_w, total_h, style="DF")

        inner_left = 22.0
        inner_w = usable_w - 8.0
        col_w = inner_w / n
        box_w = min(31.0, col_w - 3.5)
        xs = [inner_left + col_w * (i + 0.5) for i in range(n)]
        actor_idx = {a.lower(): i for i, a in enumerate(actors)}

        top_box_y = frame_y + top_pad
        lifeline_top = top_box_y + header_h
        msg_start_y = lifeline_top + 6.5
        lifeline_bot = msg_start_y + len(messages) * row_h + 2.0
        bot_box_y = lifeline_bot

        # Draw merged condition bands for consecutive messages sharing the same condition
        m_i = 0
        while m_i < len(messages):
            cond = self.clean(pick_text(messages[m_i].get("condition", ""), self.lang))
            if cond:
                m_end = m_i
                while m_end + 1 < len(messages) and self.clean(pick_text(messages[m_end + 1].get("condition", ""), self.lang)) == cond:
                    m_end += 1
                band_y = msg_start_y + m_i * row_h - 4.8
                band_h = (m_end - m_i + 1) * row_h
                self.set_fill_color(*C_PAPER_TINT)
                self.set_draw_color(*C_RULE)
                self.set_line_width(0.24)
                self.rect(20.5, band_y, usable_w - 5.0, band_h, style="DF")
                self.set_xy(21.8, band_y + 0.7)
                self.set_font(self.font_family_name, "B", 6.9)
                self.set_text_color(*C_WARN)
                self.cell(90, 3.5, f"opt [{cond}]", align="L")
                m_i = m_end + 1
            else:
                m_i += 1

        # Vertical dashed lifelines
        self.set_draw_color(*C_RULE)
        self.set_line_width(0.3)
        self.set_dash_pattern(dash=1.6, gap=1.5)
        for cx in xs:
            self.line(cx, lifeline_top, cx, lifeline_bot)
        self.set_dash_pattern()  # reset solid

        # Top & Bottom Actor Boxes
        for box_y in (top_box_y, bot_box_y):
            for i, a_name in enumerate(actors):
                is_sys = any(k in a_name.lower() for k in ("sistem", "system", "portal", "app", "server"))
                bx = xs[i] - box_w / 2.0
                self.set_fill_color(*(C_PETROL_SOFT if is_sys else C_SAND))
                self.set_draw_color(*(C_PETROL if is_sys else C_INK))
                self.set_line_width(0.35)
                self.rect(bx, box_y, box_w, header_h, style="DF", round_corners=True, corner_radius=1.5)
                self.set_xy(bx + 1.0, box_y + 2.2)
                self.set_font(self.font_family_name, "B", 8.0)
                self.set_text_color(*(C_PETROL if is_sys else C_INK))
                self.cell(box_w - 2.0, header_h - 4.4, a_name, align="C")

        # Draw each message arrow with clean white text halo
        for m_i, msg in enumerate(messages):
            src_name = self.clean(str(msg.get("from", ""))).lower()
            dst_name = self.clean(str(msg.get("to", ""))).lower()
            if src_name not in actor_idx or dst_name not in actor_idx:
                continue
            s_idx = actor_idx[src_name]
            d_idx = actor_idx[dst_name]
            x1 = xs[s_idx]
            x2 = xs[d_idx]
            y = msg_start_y + m_i * row_h + 2.5
            lbl = self.clean(f"{m_i + 1}. {pick_text(msg.get('label', ''), self.lang)}")
            is_dashed = str(msg.get("style", "solid")).lower() == "dashed"
            line_col = C_PETROL if is_dashed else C_INK

            self.set_draw_color(*line_col)
            self.set_line_width(0.35)
            if is_dashed:
                self.set_dash_pattern(dash=1.4, gap=1.2)

            if s_idx == d_idx:
                # Self-call loop on right side of lifeline
                loop_w = 11.0
                self.line(x1, y - 1.5, x1 + loop_w, y - 1.5)
                self.line(x1 + loop_w, y - 1.5, x1 + loop_w, y + 2.2)
                self.line(x1 + loop_w, y + 2.2, x1 + 1.5, y + 2.2)
                self.set_dash_pattern()
                self.draw_arrowhead(x1, y + 2.2, "left", size=1.7, color=line_col)
                self.set_font(self.font_family_name, "", 7.4)
                tw = min(self.get_string_width(lbl) + 3.0, 56.0)
                self.set_fill_color(*C_WHITE)
                self.rect(x1 + loop_w + 1.2, y - 2.3, tw, 4.4, style="F")
                self.set_xy(x1 + loop_w + 1.8, y - 2.1)
                self.set_text_color(*line_col)
                self.cell(tw - 1.0, 4.0, lbl, align="L")
            else:
                direction = "right" if x2 > x1 else "left"
                end_x = x2 - 1.5 if direction == "right" else x2 + 1.5
                self.line(x1, y, end_x, y)
                self.set_dash_pattern()
                self.draw_arrowhead(x2, y, direction, size=1.8, color=line_col)

                # Centered label with clean white halo so dashed lifelines never cut through text
                self.set_font(self.font_family_name, "", 7.5)
                span = abs(x2 - x1)
                tw = min(self.get_string_width(lbl) + 3.6, max(span - 4.0, 38.0))
                mid_x = (x1 + x2) / 2.0
                lx = max(20.0, min(190.0 - tw, mid_x - tw / 2.0))
                self.set_fill_color(*C_WHITE)
                self.rect(lx, y - 4.7, tw, 4.1, style="F")
                self.set_xy(lx, y - 4.6)
                self.set_text_color(*line_col)
                self.cell(tw, 4.0, lbl, align="C")

        self.set_fill_color(*C_WHITE)
        self.set_y(frame_y + total_h + 2.5)
        cap = self.clean(pick_text(seq.get("caption", ""), self.lang))
        if cap:
            self.set_x(18)
            self.set_font(self.font_family_name, "", 8.2)
            self.set_text_color(*C_INK_3)
            self.multi_cell(usable_w, 4.2, cap, align="C")
            self.ln(2.5)

    def draw_role_visibility_section(self, item: dict[str, Any], usable_w: float = 174.0) -> None:
        role = pick_text(item.get("role", "Role"), self.lang)
        menus = pick_list(item.get("visibleMenus", []), self.lang)
        vis_data = pick_list(item.get("visibleData", []), self.lang)
        hidden = pick_list(item.get("hiddenRestricted", []), self.lang)

        est_items = len(menus) + len(vis_data) + len(hidden)
        est_chars = sum(len(s) for s in menus + vis_data + hidden)
        est_h = 26.0 + max(est_items, est_chars / 78.0) * 4.8
        if self.get_y() + est_h > 274:
            self.add_page()

        start_y = self.get_y()
        self.set_draw_color(*C_RULE)
        self.set_line_width(0.45)
        self.line(18, start_y, 18 + usable_w, start_y)

        self.set_xy(18, start_y + 2.2)
        self.set_font(self.font_family_name, "B", 10.6)
        self.set_text_color(*C_INK)
        self.multi_cell(usable_w, 5.5, self.clean(role))
        self.ln(1.0)

        bx = 18.0
        sub_x = bx + 3.5
        leaf_x = bx + 7.5

        hdr_show = "Fitur Tampil" if self.lang == "id" else "Visible Features"
        sub_menus = "Menu & Navigasi" if self.lang == "id" else "Menus & Navigation"
        sub_data = "Cakupan Data & Aksi" if self.lang == "id" else "Data Scope & Actions"
        hdr_hide = (
            "Fitur yang Tidak Tampil & Ditolak oleh Server"
            if self.lang == "id"
            else "Hidden Features & Blocked by Server"
        )

        self.set_x(bx)
        self.set_font(self.font_family_name, "B", 8.9)
        self.set_text_color(*C_SHOW)
        self.multi_cell(usable_w, 4.6, self.clean(hdr_show))
        self.ln(0.4)

        if menus:
            self.set_x(sub_x)
            self.set_font(self.font_family_name, "B", 8.5)
            self.set_text_color(*C_INK)
            self.multi_cell(usable_w - 3.5, 4.3, self.clean(f"•  {sub_menus}"))
            self.draw_bullet_block(menus, leaf_x, usable_w - 7.5, bullet="–", font_size=8.4, line_h=4.3)
            self.ln(0.6)

        if vis_data:
            self.set_x(sub_x)
            self.set_font(self.font_family_name, "B", 8.5)
            self.set_text_color(*C_INK)
            self.multi_cell(usable_w - 3.5, 4.3, self.clean(f"•  {sub_data}"))
            self.draw_bullet_block(vis_data, leaf_x, usable_w - 7.5, bullet="–", font_size=8.4, line_h=4.3)
            self.ln(1.0)

        if hidden:
            self.set_x(bx)
            self.set_font(self.font_family_name, "B", 8.9)
            self.set_text_color(*C_HIDE)
            self.multi_cell(usable_w, 4.6, self.clean(hdr_hide))
            self.ln(0.4)
            self.draw_bullet_block(hidden, sub_x, usable_w - 3.5, bullet="•", font_size=8.4, line_h=4.3)

        self.ln(4.0)

    def draw_walkthrough_step(
        self,
        step: dict[str, Any],
        step_idx: int,
        base_dir: Path,
        project_root: Path,
        embedded_images: set[Path],
        usable_w: float = 174.0,
    ) -> None:
        num = step.get("stepNumber", step_idx)
        stage = pick_text(step.get("stage", ""), self.lang)
        actor = pick_text(step.get("actor", ""), self.lang)
        title = pick_text(step.get("title", f"Step {num}"), self.lang)
        flow_items = pick_list(step.get("flowExplanation", []), self.lang)
        vis_items = pick_list(step.get("visibleForRole", []), self.lang)
        hid_items = pick_list(step.get("hiddenForRole", []), self.lang)

        raw_shots: list[str] = []
        if step.get("screenshots") and isinstance(step["screenshots"], list):
            raw_shots = [str(s) for s in step["screenshots"] if s]
        elif step.get("screenshot"):
            raw_shots = [str(step["screenshot"])]

        resolved_shots: list[Path] = []
        for rs in raw_shots:
            rp = resolve_safe_image(rs, base_dir, project_root)
            if rp:
                resolved_shots.append(rp)

        needed_min = 148.0 if resolved_shots else 58.0
        if self.get_y() + needed_min > 274:
            self.add_page()

        top_y = self.get_y()
        self.set_draw_color(*C_RULE)
        self.set_line_width(0.45)
        self.line(18, top_y, 18 + usable_w, top_y)

        self.set_xy(18, top_y + 2.4)
        self.set_font(self.font_family_name, "B", 11.0)
        self.set_text_color(*C_INK)
        prefix = f"Langkah {num}" if self.lang == "id" else f"Step {num}"
        self.multi_cell(usable_w, 5.6, self.clean(f"{prefix} — {title}"))

        meta_parts = [p for p in (actor, stage) if p]
        if meta_parts:
            self.set_x(18)
            self.set_font(self.font_family_name, "", 8.6)
            self.set_text_color(*C_PETROL)
            role_lbl = "Peran: " if self.lang == "id" else "Role: "
            self.multi_cell(usable_w, 4.4, self.clean(role_lbl + "  ·  ".join(meta_parts)))
        self.ln(2.0)

        if len(resolved_shots) >= 2:
            pair = [(p, humanize_filename(p.stem)) for p in resolved_shots[:2]]
            self.draw_portrait_pair(pair, usable_w, max_h=88.0)
            for p in resolved_shots[:2]:
                embedded_images.add(p)
        elif len(resolved_shots) == 1:
            p = resolved_shots[0]
            self.draw_single_figure(p, f"{prefix}: {title}", usable_w, max_h=86.0)
            embedded_images.add(p)

        bx = 18.0
        list_x = bx + 3.2
        list_w = usable_w - 3.2

        lbl_flow = "Alur Proses" if self.lang == "id" else "Process Flow"
        lbl_show = f"Fitur di Layar ({actor})" if (self.lang == "id" and actor) else ("Fitur di Layar" if self.lang == "id" else "Features on Screen")
        lbl_hide = (
            f"Tidak Tampil & Ditolak Server ({actor})"
            if (self.lang == "id" and actor)
            else ("Tidak Tampil & Ditolak Server" if self.lang == "id" else "Hidden & Blocked by Server")
        )

        if flow_items:
            self.set_x(bx)
            self.set_font(self.font_family_name, "B", 8.9)
            self.set_text_color(*C_INK)
            self.multi_cell(usable_w, 4.5, self.clean(lbl_flow))
            if len(flow_items) > 1:
                self.draw_bullet_block(flow_items, list_x, list_w, font_size=8.5, line_h=4.4, numbered=True)
            else:
                self.draw_paragraph(flow_items[0], usable_w)
            self.ln(1.5)

        if vis_items:
            self.set_x(bx)
            self.set_font(self.font_family_name, "B", 8.9)
            self.set_text_color(*C_SHOW)
            self.multi_cell(usable_w, 4.5, self.clean(lbl_show))
            if len(vis_items) > 1:
                self.draw_bullet_block(vis_items, list_x, list_w, bullet="•", font_size=8.5, line_h=4.3)
            else:
                self.draw_paragraph(vis_items[0], usable_w)
            self.ln(1.5)

        if hid_items:
            self.set_x(bx)
            self.set_font(self.font_family_name, "B", 8.9)
            self.set_text_color(*C_HIDE)
            self.multi_cell(usable_w, 4.5, self.clean(lbl_hide))
            if len(hid_items) > 1:
                self.draw_bullet_block(hid_items, list_x, list_w, bullet="•", font_size=8.5, line_h=4.3)
            else:
                self.draw_paragraph(hid_items[0], usable_w)

        self.ln(5.5)

    def draw_signoff_table(self, usable_w: float = 174.0) -> None:
        if self.get_y() + 48 > 274:
            self.add_page()
        self.ln(3.0)
        hdr = "Lembar Pengesahan Dokumen" if self.lang == "id" else "Document Sign-Off"
        self.set_x(18)
        self.set_font(self.font_family_name, "B", 10.5)
        self.set_text_color(*C_INK)
        self.multi_cell(usable_w, 5.5, self.clean(hdr))
        self.ln(2.0)

        col_w = usable_w / 3.0
        top_y = self.get_y()
        box_h = 36.0
        cols = (
            [("Disusun Oleh", "Business / Product Analyst"), ("Diperiksa Oleh", "Tech Lead / Manager"), ("Disetujui Oleh", "Project Sponsor / Direktur")]
            if self.lang == "id"
            else [("Prepared By", "Business / Product Analyst"), ("Reviewed By", "Tech Lead / Manager"), ("Approved By", "Executive Sponsor")]
        )

        self.set_draw_color(*C_RULE)
        self.set_line_width(0.28)
        for idx, (label, role_hint) in enumerate(cols):
            bx = 18.0 + idx * col_w
            self.set_fill_color(*C_SAND)
            self.rect(bx, top_y, col_w, 7.5, style="DF")
            self.set_fill_color(*C_WHITE)
            self.rect(bx, top_y + 7.5, col_w, box_h - 7.5, style="D")

            self.set_xy(bx + 2, top_y + 1.6)
            self.set_font(self.font_family_name, "B", 8.4)
            self.set_text_color(*C_INK)
            self.cell(col_w - 4, 4.4, self.clean(label), align="C")

            # Signature baseline
            sig_y = top_y + box_h - 10.5
            self.set_draw_color(*C_RULE)
            self.line(bx + 7, sig_y, bx + col_w - 7, sig_y)

            self.set_xy(bx + 2, sig_y + 1.2)
            self.set_font(self.font_family_name, "", 7.5)
            self.set_text_color(*C_INK_3)
            self.cell(col_w - 4, 3.8, self.clean(role_hint), align="C")

            self.set_xy(bx + 2, sig_y + 5.2)
            lbl_dt = "Tanggal: ____ / ____ / 20__" if self.lang == "id" else "Date: ____ / ____ / 20__"
            self.cell(col_w - 4, 3.6, lbl_dt, align="C")

        self.set_y(top_y + box_h + 4.0)


def render_toc(pdf: FPDF, outline: list[Any]) -> None:
    """Callback for fpdf2 insert_toc_placeholder — renders exact automatic page numbers."""
    assert isinstance(pdf, BrdPDF)
    usable_w = 174.0
    toc_title = "Daftar Isi" if pdf.lang == "id" else "Table of Contents"

    pdf.set_xy(18, 22)
    pdf.set_font(pdf.font_family_name, "B", 16)
    pdf.set_text_color(*C_INK)
    pdf.multi_cell(usable_w, 8.0, toc_title)

    rule_y = pdf.get_y() + 1.5
    pdf.set_draw_color(*C_INK)
    pdf.set_line_width(0.55)
    pdf.line(18, rule_y, 18 + usable_w, rule_y)
    pdf.set_y(rule_y + 6.0)

    for sec in outline:
        lvl = getattr(sec, "level", 0)
        name = pdf.clean(getattr(sec, "name", ""))
        pno = str(getattr(sec, "page_number", ""))

        indent = 0.0 if lvl == 0 else 7.0
        font_style = "B" if lvl == 0 else ""
        font_size = 10.0 if lvl == 0 else 9.0
        text_col = C_INK if lvl == 0 else C_INK_2
        row_h = 7.4 if lvl == 0 else 6.0

        y = pdf.get_y()
        pdf.set_font(pdf.font_family_name, font_style, font_size)
        pdf.set_text_color(*text_col)
        pdf.set_xy(18.0 + indent, y)
        title_w = pdf.get_string_width(name)
        num_w = pdf.get_string_width(pno) + 2.0

        max_title_w = usable_w - indent - num_w - 8.0
        if title_w > max_title_w:
            name = name[: int(len(name) * (max_title_w / title_w)) - 3] + "..."
            title_w = pdf.get_string_width(name)

        pdf.cell(title_w + 1.0, row_h, name, align="L")

        # Quiet dotted leader between title and page number
        dot_start = 18.0 + indent + title_w + 3.0
        dot_end = 18.0 + usable_w - num_w - 3.0
        if dot_end > dot_start + 4.0:
            pdf.set_draw_color(*C_RULE)
            pdf.set_line_width(0.22)
            pdf.set_dash_pattern(dash=0.4, gap=1.4)
            pdf.line(dot_start, y + row_h * 0.65, dot_end, y + row_h * 0.65)
            pdf.set_dash_pattern()

        pdf.set_xy(18.0 + usable_w - num_w, y)
        pdf.set_font(pdf.font_family_name, "B" if lvl == 0 else "", font_size)
        pdf.set_text_color(*(C_PETROL if lvl == 0 else C_INK_2))
        pdf.cell(num_w, row_h, pno, align="R")
        pdf.ln(row_h + (0.6 if lvl == 0 else 0.2))


def render_brd_pdf(
    md_path: Path,
    out_path: Path,
    manifest_path: Path | None = None,
    screenshots_dir: Path | None = None,
    include_gallery: bool = True,
) -> tuple[int, int]:
    md_text = md_path.read_text(encoding="utf-8")
    title, preamble, sections = parse_markdown_sections(md_text)
    base_dir = md_path.parent
    project_root = base_dir.parent if base_dir.name.lower() == "docs" else base_dir

    manifest: dict[str, Any] = {}
    m_candidate = manifest_path if manifest_path else (base_dir / ".docs-manifest.json")
    if m_candidate.exists() and m_candidate.is_file():
        try:
            manifest = json.loads(m_candidate.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            manifest = {}

    lang = str(manifest.get("userPpt", {}).get("language") or "id")
    project = manifest.get("project") or {}
    visual_guide = manifest.get("brdVisualGuide") or {}
    usable_w = 174.0

    # Group parsed markdown sections by logical business chapter
    buckets: dict[str, list[dict[str, Any]]] = {
        "background": [],
        "objective": [],
        "scope": [],
        "non_functional": [],
        "roles": [],
        "status_flow": [],
        "decisions": [],
        "tech_stack": [],
        "closing": [],
        "other": [],
    }
    for sec in sections:
        cat = classify_section(sec["heading"])
        buckets[cat].append(sec)

    # Extract key metadata lines from preamble
    meta_map: dict[str, str] = {}
    for blk in preamble:
        if blk["type"] == "list":
            for it in blk["items"]:
                clean_it = strip_md_inline(it)
                if ":" in clean_it:
                    k, v = clean_it.split(":", 1)
                    meta_map[k.strip().lower()] = v.strip()

    pdf = BrdPDF(doc_title=title, lang=lang)
    pdf.alias_nb_pages()

    # =========================================================================
    # PAGE 1: FULL EXECUTIVE COVER PAGE (Swiss Editorial)
    # =========================================================================
    pdf.add_page()
    # Quiet warm alabaster footer zone on bottom third of Cover
    pdf.set_fill_color(*C_PAPER_TINT)
    pdf.rect(0, 198, 210, 99, style="F")
    pdf.set_draw_color(*C_RULE)
    pdf.set_line_width(0.3)
    pdf.line(0, 198, 210, 198)
    pdf.set_fill_color(*C_WHITE)

    # Crisp petrol accent rule near top-left
    pdf.set_fill_color(*C_PETROL)
    pdf.rect(22, 46, 26, 1.8, style="F")
    pdf.set_fill_color(*C_WHITE)

    # Application Title ONLY (no "BRD Terkunci:" prefix)
    pdf.set_xy(22, 56)
    pdf.set_font(pdf.font_family_name, "B", 29)
    pdf.set_text_color(*C_INK)
    pdf.multi_cell(166, 12.5, pdf.clean(title))

    pdf.ln(3.0)
    pdf.set_x(22)
    pdf.set_font(pdf.font_family_name, "B", 13.5)
    pdf.set_text_color(*C_PETROL)
    pdf.multi_cell(166, 6.5, "Business Requirements Document")

    tagline = pick_text(project.get("tagline", ""), lang)
    if tagline:
        pdf.ln(6.0)
        pdf.set_x(22)
        pdf.set_font(pdf.font_family_name, "", 11.2)
        pdf.set_text_color(*C_INK_2)
        pdf.multi_cell(156, 6.2, pdf.clean(tagline))

    # Executive Metadata Grid at bottom third of Cover
    ver = str(project.get("version") or "1.0.0")
    gen_str = datetime.datetime.now().strftime("%Y-%m-%d")
    status_str = meta_map.get("status") or ("Final & Disetujui" if lang == "id" else "Final & Approved")
    audience_str = str((manifest.get("userPpt") or {}).get("audience") or "Business Users, Operations & Management")

    meta_rows = (
        [
            ("Versi Dokumen", f"v{ver}"),
            ("Tanggal Rilis", gen_str),
            ("Status Dokumen", status_str),
            ("Target Pembaca", audience_str),
            ("Dokumen Teknis Terkait", "docs/dev-docs.html  ·  docs/blueprint.md"),
        ]
        if lang == "id"
        else [
            ("Document Version", f"v{ver}"),
            ("Release Date", gen_str),
            ("Document Status", status_str),
            ("Target Audience", audience_str),
            ("Related Technical Docs", "docs/dev-docs.html  ·  docs/blueprint.md"),
        ]
    )

    my = 212.0
    for k_lbl, v_val in meta_rows:
        pdf.set_xy(22, my)
        pdf.set_font(pdf.font_family_name, "B", 8.8)
        pdf.set_text_color(*C_INK_3)
        pdf.cell(48, 6.2, pdf.clean(k_lbl), align="L")
        pdf.set_font(pdf.font_family_name, "", 9.2)
        pdf.set_text_color(*C_INK)
        pdf.cell(118, 6.2, pdf.clean(v_val), align="L")
        my += 7.2
        pdf.set_draw_color(*C_RULE)
        pdf.set_line_width(0.18)
        pdf.line(22, my - 0.8, 188, my - 0.8)

    # =========================================================================
    # PAGE 2: AUTOMATIC TABLE OF CONTENTS (DAFTAR ISI)
    # =========================================================================
    pdf.add_page()
    pdf.insert_toc_placeholder(render_toc, pages=1, reset_page_indices=False)

    embedded_images: set[Path] = set()
    chap_num = 1

    # =========================================================================
    # BAB 1: LATAR BELAKANG
    # =========================================================================
    pdf.draw_chapter(
        f"{chap_num}. Latar Belakang" if lang == "id" else f"{chap_num}. Background & Problem Statement",
        usable_w,
        new_page=True,
    )
    chap_num += 1
    bg_items = pick_list(visual_guide.get("background", []), lang)
    if bg_items:
        for para in bg_items:
            pdf.draw_paragraph(para, usable_w)
    elif buckets["background"]:
        for sec in buckets["background"]:
            pdf.render_blocks(sec["blocks"], base_dir, project_root, embedded_images, usable_w)
    else:
        default_bg = (
            f"Dokumen Business Requirements Document (BRD) ini disusun sebagai acuan resmi pengembangan {title}. "
            "Proses operasional yang sebelumnya berjalan secara manual atau tersebar di banyak saluran menimbulkan "
            "risiko keterlambatan persetujuan, ketidaksesuaian wewenang, serta sulitnya penelusuran audit. "
            "Diperlukan satu sistem terpusat yang jelas statusnya, terjaga hak aksesnya, dan mudah dipantau."
            if lang == "id"
            else f"This Business Requirements Document (BRD) establishes the official business baseline for {title}, "
            "addressing manual workflow bottlenecks, authorization ambiguity, and auditability gaps."
        )
        pdf.draw_paragraph(default_bg, usable_w)

    # =========================================================================
    # BAB 2: TUJUAN & CAKUPAN PROYEK
    # =========================================================================
    pdf.draw_chapter(
        f"{chap_num}. Tujuan & Cakupan Proyek" if lang == "id" else f"{chap_num}. Objectives & Project Scope",
        usable_w,
        new_page=False,
    )
    chap_num += 1
    if buckets["objective"]:
        pdf.draw_subchapter("2.1 Tujuan Bisnis" if lang == "id" else "2.1 Business Objectives", usable_w, in_toc=True)
        for sec in buckets["objective"]:
            pdf.render_blocks(sec["blocks"], base_dir, project_root, embedded_images, usable_w)
    if buckets["scope"]:
        pdf.draw_subchapter("2.2 Cakupan Fitur (Termasuk & Tidak Termasuk)" if lang == "id" else "2.2 Feature Scope (In & Out of Scope)", usable_w, in_toc=True)
        for sec in buckets["scope"]:
            pdf.render_blocks(sec["blocks"], base_dir, project_root, embedded_images, usable_w)
    if buckets["non_functional"]:
        pdf.draw_subchapter("2.3 Kebutuhan Non-Fungsional & Retensi" if lang == "id" else "2.3 Non-Functional & Retention Requirements", usable_w, in_toc=True)
        for sec in buckets["non_functional"]:
            pdf.render_blocks(sec["blocks"], base_dir, project_root, embedded_images, usable_w)

    # =========================================================================
    # BAB 3: PERAN PENGGUNA & MATRIKS TAMPILAN SAAT LOGIN
    # =========================================================================
    role_matrix = visual_guide.get("roleAccessMatrix") or []
    if buckets["roles"] or role_matrix:
        pdf.draw_chapter(
            f"{chap_num}. Peran Pengguna & Matriks Hak Akses" if lang == "id" else f"{chap_num}. User Roles & UI Visibility Matrix",
            usable_w,
            new_page=True,
        )
        chap_num += 1
        if buckets["roles"]:
            pdf.draw_subchapter("3.1 Ringkasan Peran" if lang == "id" else "3.1 Role Summary", usable_w, in_toc=True)
            for sec in buckets["roles"]:
                pdf.render_blocks(sec["blocks"], base_dir, project_root, embedded_images, usable_w)
        if role_matrix:
            pdf.draw_subchapter(
                "3.2 Matriks Tampilan Saat Login (Fitur Tampil vs Ditolak Server)"
                if lang == "id"
                else "3.2 Login Visibility Matrix (Shown vs Server-Blocked)",
                usable_w,
                in_toc=True,
            )
            intro_rm = (
                "Rincian fitur yang tampil pada masing-masing peran saat login, serta fitur yang disembunyikan "
                "dari antarmuka dan ditolak secara tegas oleh server (RBAC & Anti-IDOR)."
                if lang == "id"
                else "Detailed breakdown of features displayed to each role upon login versus elements hidden "
                "in the UI and blocked server-side (RBAC & Anti-IDOR)."
            )
            pdf.draw_paragraph(intro_rm, usable_w)
            for role_item in role_matrix:
                pdf.draw_role_visibility_section(role_item, usable_w)

    # =========================================================================
    # BAB 4: DIAGRAM ALUR PROSES & INTERAKSI SISTEM (FLOWCHART & SEQUENCE)
    # =========================================================================
    fc_data = visual_guide.get("flowchart") or {}
    seq_data = visual_guide.get("sequenceDiagram") or {}
    if fc_data or seq_data or buckets["status_flow"]:
        pdf.draw_chapter(
            f"{chap_num}. Diagram Alur Proses & Interaksi Sistem"
            if lang == "id"
            else f"{chap_num}. Business Process Flowchart & Interaction Sequence",
            usable_w,
            new_page=True,
        )
        sec_idx = chap_num
        chap_num += 1

        if buckets["status_flow"]:
            for sec in buckets["status_flow"]:
                pdf.render_blocks(sec["blocks"], base_dir, project_root, embedded_images, usable_w)

        if fc_data and fc_data.get("nodes"):
            pdf.draw_subchapter(
                f"{sec_idx}.1 Flowchart Alur Proses Bisnis" if lang == "id" else f"{sec_idx}.1 Business Process Flowchart",
                usable_w,
                in_toc=True,
            )
            if fc_data.get("intro"):
                pdf.draw_paragraph(pick_text(fc_data["intro"], lang), usable_w)
            pdf.draw_vector_flowchart(fc_data, usable_w)
            fc_expl = pick_list(fc_data.get("explanations", []), lang)
            if fc_expl:
                pdf.set_x(18)
                pdf.set_font(pdf.font_family_name, "B", 9.2)
                pdf.set_text_color(*C_INK)
                pdf.multi_cell(usable_w, 5.0, "Penjelasan Alur Flowchart:" if lang == "id" else "Flowchart Explanation:")
                pdf.draw_bullet_block(fc_expl, 21.0, usable_w - 3.0, font_size=8.8, line_h=4.6, numbered=True)
                pdf.ln(2.0)

        if seq_data and seq_data.get("messages"):
            pdf.add_page()
            pdf.draw_subchapter(
                f"{sec_idx}.2 Sequence Diagram Interaksi Peran & Sistem"
                if lang == "id"
                else f"{sec_idx}.2 Role & System Sequence Diagram",
                usable_w,
                in_toc=True,
            )
            if seq_data.get("intro"):
                pdf.draw_paragraph(pick_text(seq_data["intro"], lang), usable_w)
            pdf.draw_vector_sequence(seq_data, usable_w)
            seq_expl = pick_list(seq_data.get("explanations", []), lang)
            if seq_expl:
                pdf.set_x(18)
                pdf.set_font(pdf.font_family_name, "B", 9.2)
                pdf.set_text_color(*C_INK)
                pdf.multi_cell(usable_w, 5.0, "Penjelasan Sequence Diagram:" if lang == "id" else "Sequence Diagram Explanation:")
                pdf.draw_bullet_block(seq_expl, 21.0, usable_w - 3.0, font_size=8.8, line_h=4.6, numbered=True)
                pdf.ln(2.0)

    # =========================================================================
    # BAB 5: ALUR APLIKASI & PANDUAN FITUR PER LAYAR (BERGAMBAR)
    # =========================================================================
    walkthrough = visual_guide.get("endToEndWalkthrough") or []
    if walkthrough:
        pdf.draw_chapter(
            f"{chap_num}. Alur Aplikasi & Panduan Fitur per Layar"
            if lang == "id"
            else f"{chap_num}. End-to-End Application Flow & Screen Guide",
            usable_w,
            new_page=True,
        )
        chap_num += 1
        wt_intro = (
            "Penelusuran alur aplikasi dari awal hingga selesai menggunakan tangkapan layar aktual. "
            "Setiap layar dilengkapi langkah proses, daftar fitur yang tampil, serta pembatasan akses bagi peran terkait."
            if lang == "id"
            else "Start-to-finish walkthrough with actual application screenshots detailing process flow, "
            "on-screen features, and server-enforced restrictions per role."
        )
        pdf.draw_paragraph(wt_intro, usable_w)
        pdf.ln(1.5)
        for idx, step in enumerate(walkthrough, start=1):
            pdf.draw_walkthrough_step(step, idx, base_dir, project_root, embedded_images, usable_w)

    # =========================================================================
    # BAB 6: LOG KEPUTUSAN BISNIS & ATURAN TAMBAHAN
    # =========================================================================
    if buckets["decisions"] or buckets["other"]:
        pdf.draw_chapter(
            f"{chap_num}. Log Keputusan Bisnis & Aturan Tambahan"
            if lang == "id"
            else f"{chap_num}. Business Decisions & Governance Log",
            usable_w,
            new_page=True,
        )
        chap_num += 1
        for sec in buckets["decisions"] + buckets["other"]:
            pdf.draw_subchapter(strip_heading_num(sec["heading"]), usable_w, in_toc=False)
            pdf.render_blocks(sec["blocks"], base_dir, project_root, embedded_images, usable_w)
        if buckets["tech_stack"]:
            tech_note = (
                "Catatan: Rincian teknis implementasi (Tech Stack, ERD, skema database, dan kontrak API) "
                "didokumentasikan secara terpisah pada dokumen teknis docs/blueprint.md dan docs/dev-docs.html."
                if lang == "id"
                else "Note: Technical implementation details (Tech Stack, ERD, database schema, and API contracts) "
                "are documented separately in docs/blueprint.md and docs/dev-docs.html."
            )
            pdf.draw_paragraph(tech_note, usable_w, muted=True)

    # Fallback Appendix for any unreferenced screenshots
    if include_gallery:
        shots_dir = screenshots_dir if screenshots_dir else (base_dir / "screenshots")
        if shots_dir.exists() and shots_dir.is_dir():
            candidates = sorted(
                p.resolve()
                for p in shots_dir.iterdir()
                if p.is_file() and p.suffix.lower() in ALLOWED_IMG_EXTS and p.resolve() not in embedded_images
            )
            valid_shots: list[Path] = []
            for p in candidates:
                try:
                    p.relative_to(project_root.resolve())
                    valid_shots.append(p)
                except ValueError:
                    continue
            if valid_shots:
                pdf.draw_chapter("Lampiran: Tampilan Tambahan" if lang == "id" else "Appendix: Additional Screens", usable_w, new_page=True)
                for idx, p in enumerate(valid_shots, start=1):
                    pdf.draw_single_figure(p, f"Gambar Tambahan {idx} — {humanize_filename(p.stem)}", usable_w, max_h=92.0)
                    embedded_images.add(p)

    # =========================================================================
    # BAB 7: PENUTUP & LEMBAR PENGESAHAN
    # =========================================================================
    pdf.draw_chapter(
        f"{chap_num}. Penutup & Lembar Pengesahan" if lang == "id" else f"{chap_num}. Closing & Document Sign-Off",
        usable_w,
        new_page=True,
    )
    closing_cfg = visual_guide.get("closing") or {}
    closing_paras = pick_list(closing_cfg.get("summary", []), lang)
    if closing_paras:
        for para in closing_paras:
            pdf.draw_paragraph(para, usable_w)
    else:
        default_closing = (
            f"Dokumen Business Requirements Document (BRD) {title} ini menjadi dasar resmi kesepakatan kebutuhan bisnis, "
            "alur kerja, hak akses antar peran, dan kriteria penerimaan aplikasi. Perubahan aturan bisnis di luar cakupan "
            "yang telah disepakati pada dokumen ini akan dicatat melalui mekanisme perubahan kebutuhan (Change Request) "
            "untuk rilis berikutnya."
            if lang == "id"
            else f"This Business Requirements Document (BRD) serves as the approved baseline for {title}. "
            "Any scope modifications beyond this release will be tracked through a formal Change Request."
        )
        pdf.draw_paragraph(default_closing, usable_w)

    boundaries = pick_list(closing_cfg.get("boundaries", []), lang) or pick_list(
        (manifest.get("userPpt") or {}).get("scopeAndBoundaries", []), lang
    )
    if boundaries:
        pdf.draw_subchapter("Batasan Rilis & Kesiapan Implementasi" if lang == "id" else "Release Boundaries & Readiness", usable_w, in_toc=False)
        pdf.draw_bullet_block(boundaries, 21.0, usable_w - 3.0, bullet="•", font_size=9.0, line_h=4.8)
        pdf.ln(3.0)

    pdf.draw_signoff_table(usable_w)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return pdf.page_no(), len(embedded_images)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Enterprise BRD PDF v2.3 (Cover, Auto-TOC, Vector Flowchart & Sequence Diagram, Visual Walkthrough, Sign-Off)."
    )
    parser.add_argument("--brd", required=True, help="Path to docs/brd-clarified.md")
    parser.add_argument("--out", required=True, help="Output PDF path (e.g., docs/brd-final.pdf)")
    parser.add_argument("--manifest", default=None, help="Optional path to .docs-manifest.json containing brdVisualGuide")
    parser.add_argument("--screenshots", default=None, help="Optional fallback directory for screenshots")
    parser.add_argument("--no-screenshots", action="store_true", help="Disable automatic fallback screenshot appendix")
    args = parser.parse_args()

    brd_path = Path(args.brd).resolve()
    if not brd_path.exists():
        raise SystemExit(f"Error: BRD markdown file not found: {brd_path}")

    manifest_path = Path(args.manifest).resolve() if args.manifest else None
    shots_dir = Path(args.screenshots).resolve() if args.screenshots else None
    out_path = Path(args.out).resolve()
    pages, img_count = render_brd_pdf(
        brd_path,
        out_path,
        manifest_path=manifest_path,
        screenshots_dir=shots_dir,
        include_gallery=not args.no_screenshots,
    )
    print(f"Generated Enterprise BRD PDF v2.3 ({pages} pages, {img_count} screenshots) -> {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
