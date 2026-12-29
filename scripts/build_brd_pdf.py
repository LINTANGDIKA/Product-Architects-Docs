#!/usr/bin/env python3
"""
Executive BRD PDF Generator for product-architect-docs (v1.4).

Converts `docs/brd-clarified.md` into a polished, shareable PDF document
(`docs/brd-final.pdf`) with:
- Structured BRD text & crisp tables
- Role Visibility Matrix (what each role sees upon login vs what is hidden &
  blocked on the server) from `manifest.brdVisualGuide.roleAccessMatrix`
- End-to-End Visual Walkthrough (ordered step-by-step screenshots paired with
  process flow narrative, visible UI for the actor, and hidden/restricted items)
  from `manifest.brdVisualGuide.endToEndWalkthrough`
- Inline Markdown images `![Caption](screenshots/...)` and automatic fallback
  screenshot gallery for any remaining images in `docs/screenshots/`

Security guarantees:
- Uses strictly pinned `fpdf2==2.9.0` + `pillow==13.0.0` from requirements.txt.
- 100% offline: rejects remote URLs (http/https) and enforces strict path-containment
  so image paths can never traverse outside the project root.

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

# Editorial Corporate Palette (matches User Guide PPT & Dev Docs)
C_DARK = (15, 23, 42)          # #0F172A
C_DARK_SOFT = (30, 41, 59)     # #1E293B
C_ACCENT = (13, 148, 136)      # #0D9488
C_ACCENT_BG = (240, 253, 250)  # #F0FDFA
C_TEXT = (30, 41, 59)          # #1E293B
C_MUTED = (100, 116, 139)      # #64748B
C_ROW_ALT = (241, 245, 249)    # #F1F5F9
C_BORDER = (203, 213, 225)     # #CBD5E1
C_WHITE = (255, 255, 255)
C_SHOW = (21, 128, 61)         # #15803D Green 700
C_HIDE = (185, 28, 28)         # #B91C1C Red 700
C_HIDE_BG = (254, 242, 242)    # #FEF2F2 Red 50

ALLOWED_IMG_EXTS = {".png", ".jpg", ".jpeg"}

FONT_CANDIDATES = [
    (Path(r"C:\Windows\Fonts\segoeui.ttf"), Path(r"C:\Windows\Fonts\segoeuib.ttf")),
    (Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")),
    (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    (Path("/System/Library/Fonts/Supplemental/Arial.ttf"), Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")),
]

IMG_LINE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")


def strip_md_inline(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    return text.strip()


def sanitize_for_core_font(text: str) -> str:
    replacements = {
        "→": "->",
        "←": "<-",
        "≤": "<=",
        "≥": ">=",
        "–": "-",
        "—": "-",
        "•": "-",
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


def resolve_safe_image(raw_ref: str, base_dir: Path, project_root: Path) -> Path | None:
    """Resolve a local image path safely, blocking remote URLs and path traversal."""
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


class BrdPDF(FPDF):
    def __init__(self, doc_title: str) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.doc_title = doc_title
        self.unicode_font = False
        self.font_family_name = "Helvetica"
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(16, 18, 16)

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
        self.set_y(8)
        self.set_font(self.font_family_name, "B", 8.5)
        self.set_text_color(*C_MUTED)
        self.cell(0, 5, self.clean(self.doc_title), align="L")
        self.set_draw_color(*C_BORDER)
        self.line(16, 14, 194, 14)
        self.set_y(18)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_draw_color(*C_BORDER)
        self.line(16, self.get_y() - 1.5, 194, self.get_y() - 1.5)
        self.set_font(self.font_family_name, "", 8.5)
        self.set_text_color(*C_MUTED)
        self.cell(90, 5, "Business Requirements Document (BRD)", align="L")
        self.cell(0, 5, f"Page {self.page_no()} / {{nb}}", align="R")

    def draw_h2(self, text: str, usable_w: float = 178.0) -> None:
        if self.get_y() > 248:
            self.add_page()
        self.ln(3)
        y_bar = self.get_y() + 1.2
        self.set_fill_color(*C_ACCENT)
        self.rect(16, y_bar, 2.2, 5.5, style="F")
        self.set_fill_color(*C_WHITE)
        self.set_x(20.5)
        self.set_font(self.font_family_name, "B", 12.5)
        self.set_text_color(*C_DARK)
        self.multi_cell(usable_w - 4.5, 7, self.clean(text))
        self.ln(1.5)

    def draw_single_figure(self, img_path: Path, caption: str, usable_w: float = 178.0, max_h: float = 96.0) -> None:
        dims = get_image_size(img_path)
        if not dims:
            return
        px_w, px_h = dims
        aspect = px_w / px_h

        pad = 2.5
        inner_max_w = usable_w - pad * 2
        draw_w = inner_max_w
        draw_h = draw_w / aspect
        if draw_h > max_h:
            draw_h = max_h
            draw_w = draw_h * aspect

        total_block_h = draw_h + pad * 2 + 8.5
        if self.get_y() + total_block_h > 276:
            self.add_page()

        box_x = 16.0
        box_y = self.get_y()
        box_h = draw_h + pad * 2
        self.set_fill_color(*C_ROW_ALT)
        self.set_draw_color(*C_BORDER)
        self.set_line_width(0.25)
        self.rect(box_x, box_y, usable_w, box_h, style="DF")

        img_x = box_x + (usable_w - draw_w) / 2.0
        img_y = box_y + pad
        self.image(str(img_path), x=img_x, y=img_y, w=draw_w, h=draw_h)
        self.set_draw_color(*C_BORDER)
        self.rect(img_x, img_y, draw_w, draw_h, style="D")

        self.set_xy(box_x, box_y + box_h + 1.2)
        self.set_font(self.font_family_name, "B", 8.3)
        self.set_text_color(*C_MUTED)
        self.multi_cell(usable_w, 4.3, self.clean(caption), align="C")
        self.set_fill_color(*C_WHITE)
        self.ln(2.5)

    def draw_portrait_pair(self, pair: list[tuple[Path, str]], usable_w: float = 178.0, max_h: float = 95.0) -> None:
        gap = 6.0
        col_w = (usable_w - gap) / 2.0
        pad = 2.5
        inner_max_w = col_w - pad * 2

        computed: list[tuple[Path, str, float, float]] = []
        max_draw_h = 0.0
        for img_path, caption in pair:
            dims = get_image_size(img_path)
            if not dims:
                continue
            aspect = dims[0] / dims[1]
            dw = inner_max_w
            dh = dw / aspect
            if dh > max_h:
                dh = max_h
                dw = dh * aspect
            max_draw_h = max(max_draw_h, dh)
            computed.append((img_path, caption, dw, dh))

        if not computed:
            return

        box_h = max_draw_h + pad * 2
        total_block_h = box_h + 9.0
        if self.get_y() + total_block_h > 276:
            self.add_page()

        top_y = self.get_y()
        for idx, (img_path, caption, dw, dh) in enumerate(computed):
            bx = 16.0 + idx * (col_w + gap)
            self.set_fill_color(*C_ROW_ALT)
            self.set_draw_color(*C_BORDER)
            self.set_line_width(0.25)
            self.rect(bx, top_y, col_w, box_h, style="DF")

            ix = bx + (col_w - dw) / 2.0
            iy = top_y + (box_h - dh) / 2.0
            self.image(str(img_path), x=ix, y=iy, w=dw, h=dh)
            self.rect(ix, iy, dw, dh, style="D")

            self.set_xy(bx, top_y + box_h + 1.2)
            self.set_font(self.font_family_name, "B", 8.2)
            self.set_text_color(*C_MUTED)
            self.multi_cell(col_w, 4.2, self.clean(caption), align="C")

        self.set_y(top_y + box_h + 8.5)
        self.set_fill_color(*C_WHITE)

    def draw_labeled_line(self, label: str, body: str, label_color: tuple[int, int, int], x: float, w: float) -> None:
        self.set_x(x)
        self.set_font(self.font_family_name, "B", 8.6)
        self.set_text_color(*label_color)
        self.multi_cell(w, 4.4, self.clean(label))
        self.set_x(x)
        self.set_font(self.font_family_name, "", 8.8)
        self.set_text_color(*C_TEXT)
        self.multi_cell(w, 4.6, self.clean(body))
        self.ln(1.2)

    def draw_role_visibility_card(self, item: dict[str, Any], lang: str, usable_w: float = 178.0) -> None:
        role = pick_text(item.get("role", "Role"), lang)
        landing = pick_text(item.get("landingPage", ""), lang)
        menus = pick_text(item.get("visibleMenus", []), lang)
        vis_data = pick_text(item.get("visibleData", ""), lang)
        hidden = pick_text(item.get("hiddenRestricted", ""), lang)

        # Estimate height conservatively to keep card intact on a page
        est_lines = (len(menus) + len(vis_data) + len(hidden)) / 92.0 + 6.5
        if self.get_y() + est_lines * 4.8 + 14 > 276:
            self.add_page()

        start_y = self.get_y()
        # Header band
        self.set_fill_color(*C_DARK)
        self.rect(16, start_y, usable_w, 8.0, style="F")
        self.set_xy(19, start_y + 1.4)
        self.set_font(self.font_family_name, "B", 9.5)
        self.set_text_color(*C_WHITE)
        self.cell(80, 5.2, self.clean(role.upper()), align="L")

        if landing:
            self.set_font(self.font_family_name, "", 8.2)
            self.set_text_color(148, 163, 184)
            lbl = "Halaman awal: " if lang == "id" else "Landing page: "
            self.cell(usable_w - 86, 5.2, self.clean(lbl + landing), align="R")

        self.set_y(start_y + 9.5)
        body_x = 19.5
        body_w = usable_w - 7.0

        lbl_menus = "TAMPIL — Menu & Navigasi:" if lang == "id" else "VISIBLE — Menus & Navigation:"
        lbl_data = "TAMPIL — Cakupan Data & Aksi:" if lang == "id" else "VISIBLE — Data Scope & Actions:"
        lbl_hide = "TIDAK TAMPIL & DIBLOKIR SERVER:" if lang == "id" else "HIDDEN & BLOCKED ON SERVER:"

        if menus:
            self.draw_labeled_line(lbl_menus, menus, C_SHOW, body_x, body_w)
        if vis_data:
            self.draw_labeled_line(lbl_data, vis_data, C_ACCENT, body_x, body_w)
        if hidden:
            self.draw_labeled_line(lbl_hide, hidden, C_HIDE, body_x, body_w)

        end_y = self.get_y() + 1.2
        self.set_draw_color(*C_BORDER)
        self.set_line_width(0.25)
        self.rect(16, start_y, usable_w, end_y - start_y, style="D")
        self.set_fill_color(*C_WHITE)
        self.set_y(end_y + 3.5)

    def draw_walkthrough_step(
        self,
        step: dict[str, Any],
        step_idx: int,
        base_dir: Path,
        project_root: Path,
        embedded_images: set[Path],
        lang: str,
        usable_w: float = 178.0,
    ) -> None:
        num = step.get("stepNumber", step_idx)
        stage = pick_text(step.get("stage", ""), lang)
        actor = pick_text(step.get("actor", ""), lang)
        title = pick_text(step.get("title", f"Step {num}"), lang)
        flow_txt = pick_text(step.get("flowExplanation", ""), lang)
        vis_txt = pick_text(step.get("visibleForRole", ""), lang)
        hid_txt = pick_text(step.get("hiddenForRole", ""), lang)

        # Resolve single screenshot or list of screenshots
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

        # Ensure header + image start cleanly together (each visual step gets comfortable space)
        needed_min = 135.0 if resolved_shots else 55.0
        if self.get_y() + needed_min > 276:
            self.add_page()

        # Step badge & title header
        top_y = self.get_y()
        badge_prefix = f"LANGKAH {num}" if lang == "id" else f"STEP {num}"
        badge_txt = f"{badge_prefix}  •  {actor.upper()}" if actor else badge_prefix
        if stage:
            badge_txt += f"  •  {stage.upper()}"

        self.set_fill_color(*C_ACCENT_BG)
        self.set_draw_color(*C_ACCENT)
        self.set_line_width(0.3)
        self.rect(16, top_y, usable_w, 14.0, style="DF")
        self.set_fill_color(*C_ACCENT)
        self.rect(16, top_y, 3.0, 14.0, style="F")

        self.set_xy(21.5, top_y + 1.5)
        self.set_font(self.font_family_name, "B", 8.0)
        self.set_text_color(*C_ACCENT)
        self.cell(usable_w - 8, 4.2, self.clean(badge_txt))

        self.set_xy(21.5, top_y + 6.2)
        self.set_font(self.font_family_name, "B", 11.0)
        self.set_text_color(*C_DARK)
        self.cell(usable_w - 8, 6.0, self.clean(title))

        self.set_fill_color(*C_WHITE)
        self.set_y(top_y + 16.0)

        # Render screenshots (2-up if 2 portrait shots, else single framed shots)
        if len(resolved_shots) >= 2:
            pair = [(p, f"{title} — {humanize_filename(p.stem)}") for p in resolved_shots[:2]]
            self.draw_portrait_pair(pair, usable_w, max_h=92.0)
            for p in resolved_shots[:2]:
                embedded_images.add(p)
        elif len(resolved_shots) == 1:
            p = resolved_shots[0]
            self.draw_single_figure(p, f"Tampilan {badge_prefix}: {title}", usable_w, max_h=88.0)
            embedded_images.add(p)

        # Narrative explanation card directly beneath image
        box_y = self.get_y()
        self.set_y(box_y + 2.0)
        bx = 19.5
        bw = usable_w - 7.0

        lbl_flow = "ALUR PROSES (END-TO-END):" if lang == "id" else "PROCESS FLOW (END-TO-END):"
        lbl_show = f"YANG TAMPIL UNTUK {actor.upper()}:" if (lang == "id" and actor) else ("YANG TAMPIL DI LAYAR:" if lang == "id" else "VISIBLE ON SCREEN:")
        lbl_hide = f"YANG TIDAK TAMPIL / DIBATASI ({actor.upper()}):" if (lang == "id" and actor) else ("YANG TIDAK TAMPIL / DIBATASI:" if lang == "id" else "HIDDEN / RESTRICTED:")

        if flow_txt:
            self.draw_labeled_line(lbl_flow, flow_txt, C_DARK, bx, bw)
        if vis_txt:
            self.draw_labeled_line(lbl_show, vis_txt, C_SHOW, bx, bw)
        if hid_txt:
            self.draw_labeled_line(lbl_hide, hid_txt, C_HIDE, bx, bw)

        end_y = self.get_y() + 1.0
        self.set_draw_color(*C_BORDER)
        self.set_line_width(0.25)
        self.rect(16, box_y, usable_w, end_y - box_y, style="D")
        self.set_fill_color(*C_WHITE)
        self.set_y(end_y + 5.0)


def parse_markdown_blocks(md_text: str) -> tuple[str, list[dict[str, Any]]]:
    lines = md_text.splitlines()
    title = "Business Requirements Document"
    blocks: list[dict[str, Any]] = []
    i = 0

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("# ") and not stripped.startswith("## "):
            title = strip_md_inline(stripped[2:])
            i += 1
            continue

        if stripped.startswith("## "):
            blocks.append({"type": "h2", "text": stripped[3:].strip()})
            i += 1
            continue

        if stripped.startswith("### "):
            blocks.append({"type": "h3", "text": stripped[4:].strip()})
            i += 1
            continue

        m_img = IMG_LINE_RE.match(stripped)
        if m_img:
            blocks.append({"type": "image", "alt": m_img.group(1).strip(), "src": m_img.group(2).strip()})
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
            blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue

        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            blocks.append({"type": "list", "items": items})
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
        blocks.append({"type": "paragraph", "text": " ".join(para_lines)})

    return title, blocks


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


def render_brd_pdf(
    md_path: Path,
    out_path: Path,
    manifest_path: Path | None = None,
    screenshots_dir: Path | None = None,
    include_gallery: bool = True,
) -> tuple[int, int]:
    md_text = md_path.read_text(encoding="utf-8")
    title, blocks = parse_markdown_blocks(md_text)
    base_dir = md_path.parent
    project_root = base_dir.parent if base_dir.name.lower() == "docs" else base_dir

    # Load optional manifest for brdVisualGuide (auto-detect sibling .docs-manifest.json if omitted)
    manifest: dict[str, Any] = {}
    m_candidate = manifest_path if manifest_path else (base_dir / ".docs-manifest.json")
    if m_candidate.exists() and m_candidate.is_file():
        try:
            manifest = json.loads(m_candidate.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            manifest = {}

    lang = str(manifest.get("userPpt", {}).get("language") or "id")
    visual_guide = manifest.get("brdVisualGuide") or {}

    pdf = BrdPDF(doc_title=title)
    pdf.alias_nb_pages()
    pdf.add_page()

    # Cover Header Banner on Page 1
    pdf.set_fill_color(*C_DARK)
    pdf.rect(0, 0, 210, 44, style="F")
    pdf.set_fill_color(*C_ACCENT)
    pdf.rect(0, 44, 210, 1.8, style="F")

    pdf.set_xy(16, 10)
    pdf.set_font(pdf.font_family_name, "B", 9)
    pdf.set_text_color(*C_ACCENT)
    pdf.cell(0, 5, "BUSINESS REQUIREMENTS DOCUMENT (FINAL & LOCKED)")

    pdf.set_xy(16, 17)
    pdf.set_font(pdf.font_family_name, "B", 18)
    pdf.set_text_color(*C_WHITE)
    pdf.multi_cell(178, 8, pdf.clean(title))

    pdf.set_xy(16, 35)
    pdf.set_font(pdf.font_family_name, "", 9)
    pdf.set_text_color(203, 213, 225)
    gen_str = datetime.datetime.now().strftime("%Y-%m-%d")
    pdf.cell(0, 5, pdf.clean(f"Source: {md_path.name}  •  Exported: {gen_str}"))

    pdf.set_fill_color(*C_WHITE)
    pdf.set_y(52)

    usable_w = 178.0
    embedded_images: set[Path] = set()

    for blk in blocks:
        btype = blk["type"]

        if btype == "h2":
            pdf.draw_h2(blk["text"], usable_w)

        elif btype == "h3":
            if pdf.get_y() > 258:
                pdf.add_page()
            pdf.ln(1.5)
            pdf.set_x(16)
            pdf.set_font(pdf.font_family_name, "B", 10.5)
            pdf.set_text_color(*C_ACCENT)
            pdf.multi_cell(usable_w, 6, pdf.clean(blk["text"]))
            pdf.ln(1)

        elif btype == "image":
            resolved = resolve_safe_image(blk["src"], base_dir, project_root)
            if resolved:
                caption = blk["alt"] or humanize_filename(resolved.stem)
                pdf.draw_single_figure(resolved, caption, usable_w)
                embedded_images.add(resolved)

        elif btype == "paragraph":
            pdf.set_x(16)
            pdf.set_font(pdf.font_family_name, "", 9.5)
            pdf.set_text_color(*C_TEXT)
            pdf.multi_cell(usable_w, 5.5, pdf.clean(blk["text"]))
            pdf.ln(2)

        elif btype == "list":
            pdf.set_font(pdf.font_family_name, "", 9.5)
            pdf.set_text_color(*C_TEXT)
            bullet = "•" if pdf.unicode_font else "-"
            for item in blk["items"]:
                pdf.set_x(19)
                pdf.multi_cell(usable_w - 3, 5.3, f"{bullet}  {pdf.clean(item)}")
                pdf.ln(0.6)
            pdf.ln(1.5)

        elif btype == "table":
            headers = blk["headers"]
            rows = blk["rows"]
            col_w = compute_col_widths(headers, rows, usable_w)
            pdf.set_draw_color(*C_BORDER)
            pdf.set_fill_color(*C_WHITE)
            pdf.set_line_width(0.2)
            pdf.set_font(pdf.font_family_name, "", 8.5)
            pdf.set_text_color(*C_TEXT)
            heading_style = FontFace(emphasis="BOLD", color=C_WHITE, fill_color=C_DARK)

            with pdf.table(
                col_widths=col_w,
                width=int(usable_w),
                borders_layout=TableBordersLayout.HORIZONTAL_LINES,
                headings_style=heading_style,
                cell_fill_color=C_ROW_ALT,
                cell_fill_mode="EVEN_ROWS",
                line_height=5.0,
                padding=2.2,
                text_align="LEFT",
            ) as table:
                hdr_row = table.row()
                for h_text in headers:
                    hdr_row.cell(pdf.clean(h_text))
                for r_cells in rows:
                    row = table.row()
                    for c_text in r_cells:
                        row.cell(pdf.clean(c_text))
            pdf.set_fill_color(*C_WHITE)
            pdf.ln(3)

    # Section A: Role Visibility Matrix (What Appears vs What Is Hidden Upon Login)
    role_matrix = visual_guide.get("roleAccessMatrix") or []
    if role_matrix:
        pdf.add_page()
        sec_title = (
            "10. Matriks Tampilan & Hak Akses per Peran (Saat Login)"
            if lang == "id"
            else "10. Role-Based UI Visibility & Access Matrix (Upon Login)"
        )
        sec_intro = (
            "Bagian ini menjelaskan secara rinci menu, data, dan aksi yang tampil di layar saat masing-masing peran masuk (login), "
            "serta bagian yang sengaja disembunyikan di antarmuka dan diblokir di sisi server (RBAC & Anti-IDOR)."
            if lang == "id"
            else "This section details the exact menus, data scope, and actions visible to each role upon login, "
            "alongside elements hidden from the UI and strictly blocked on the server (RBAC & Anti-IDOR)."
        )
        pdf.draw_h2(sec_title, usable_w)
        pdf.set_x(16)
        pdf.set_font(pdf.font_family_name, "", 9.2)
        pdf.set_text_color(*C_MUTED)
        pdf.multi_cell(usable_w, 5.0, pdf.clean(sec_intro))
        pdf.ln(3.5)

        for role_item in role_matrix:
            pdf.draw_role_visibility_card(role_item, lang, usable_w)

    # Section B: End-to-End Application Flow Walkthrough with Annotated Screenshots
    walkthrough = visual_guide.get("endToEndWalkthrough") or []
    if walkthrough:
        pdf.add_page()
        wt_title = (
            "11. Alur Aplikasi End-to-End & Penjelasan Tampilan Layar"
            if lang == "id"
            else "11. End-to-End Application Flow & Annotated Screen Guide"
        )
        wt_intro = (
            "Panduan visual berikut menelusuri perjalanan aplikasi dari awal hingga selesai secara berurutan, "
            "dilengkapi tangkapan layar aktual serta rincian elemen yang tampil dan yang dibatasi bagi peran pelaku."
            if lang == "id"
            else "This visual walkthrough traces the application lifecycle from start to finish with actual screenshots, "
            "explaining the flow, visible UI elements, and role-restricted controls at each stage."
        )
        pdf.draw_h2(wt_title, usable_w)
        pdf.set_x(16)
        pdf.set_font(pdf.font_family_name, "", 9.2)
        pdf.set_text_color(*C_MUTED)
        pdf.multi_cell(usable_w, 5.0, pdf.clean(wt_intro))
        pdf.ln(3.5)

        for idx, step in enumerate(walkthrough, start=1):
            pdf.draw_walkthrough_step(step, idx, base_dir, project_root, embedded_images, lang, usable_w)

    # Fallback Appendix: any remaining unreferenced screenshots in docs/screenshots/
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
                landscape: list[tuple[Path, str]] = []
                portrait: list[tuple[Path, str]] = []
                for p in valid_shots:
                    dims = get_image_size(p)
                    if not dims:
                        continue
                    cap = humanize_filename(p.stem)
                    if dims[1] > dims[0] * 1.1:
                        portrait.append((p, cap))
                    else:
                        landscape.append((p, cap))

                pdf.add_page()
                pdf.draw_h2("Lampiran Tambahan: Tampilan Antarmuka Lainnya", usable_w)
                fig_num = 1
                for img_path, cap in landscape:
                    pdf.draw_single_figure(img_path, f"Gambar Tambahan {fig_num} — {cap}", usable_w, max_h=96.0)
                    embedded_images.add(img_path)
                    fig_num += 1
                for idx in range(0, len(portrait), 2):
                    chunk = portrait[idx : idx + 2]
                    labeled = []
                    for img_path, cap in chunk:
                        labeled.append((img_path, f"Gambar Tambahan {fig_num} — {cap} (Mobile)"))
                        embedded_images.add(img_path)
                        fig_num += 1
                    pdf.draw_portrait_pair(labeled, usable_w, max_h=105.0)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return pdf.page_no(), len(embedded_images)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate executive BRD PDF with Role Visibility Matrix and End-to-End Annotated Screenshots."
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
    print(f"Generated BRD PDF ({pages} pages, {img_count} screenshots) -> {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
