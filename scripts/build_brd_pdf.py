#!/usr/bin/env python3
"""
Executive BRD PDF Generator for product-architect-docs (v1.3).

Converts `docs/brd-clarified.md` into a polished, shareable PDF document
(`docs/brd-final.pdf`) — including embedded application UI screenshots!

Supports:
- Inline Markdown images: `![Caption](screenshots/dashboard.png)`
- Automatic screenshot appendix from `docs/screenshots/` (or `--screenshots <dir>`),
  with smart layout: desktop/landscape shots render full-width with crisp framing,
  and mobile/portrait shots pair neatly side-by-side (2 per row).

Security guarantees:
- Uses strictly pinned `fpdf2==2.9.0` + `pillow==13.0.0` from requirements.txt.
- 100% offline: rejects remote URLs (http/https) and enforces strict path-containment
  so markdown image paths can never traverse outside the project root.

Run:
  uv run --with-requirements requirements.txt python build_brd_pdf.py \
      --brd docs/brd-clarified.md --out docs/brd-final.pdf
"""

from __future__ import annotations

import argparse
import datetime
import re
from pathlib import Path
from typing import Any

from fpdf import FPDF
from fpdf.enums import TableBordersLayout
from fpdf.fonts import FontFace
from PIL import Image

# Editorial Corporate Palette (matches User Guide PPT & Dev Docs)
C_DARK = (15, 23, 42)         # #0F172A
C_ACCENT = (13, 148, 136)     # #0D9488
C_TEXT = (30, 41, 59)         # #1E293B
C_MUTED = (100, 116, 139)     # #64748B
C_ROW_ALT = (241, 245, 249)   # #F1F5F9
C_BORDER = (203, 213, 225)    # #CBD5E1
C_WHITE = (255, 255, 255)

ALLOWED_IMG_EXTS = {".png", ".jpg", ".jpeg"}

FONT_CANDIDATES = [
    (Path(r"C:\Windows\Fonts\segoeui.ttf"), Path(r"C:\Windows\Fonts\segoeuib.ttf")),
    (Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")),
    (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    (Path("/System/Library/Fonts/Supplemental/Arial.ttf"), Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")),
]

IMG_LINE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")


def strip_md_inline(text: str) -> str:
    """Remove simple inline markdown formatting (**bold**, `code`, [label](url))."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    return text.strip()


def sanitize_for_core_font(text: str) -> str:
    """Fallback replacement when only built-in Helvetica is available."""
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


def resolve_safe_image(raw_ref: str, base_dir: Path, project_root: Path) -> Path | None:
    """Resolve a local image path safely, blocking remote URLs and path traversal."""
    ref = raw_ref.strip().strip('"').strip("'")
    if not ref or re.match(r"^[a-zA-Z]+://", ref):
        return None
    candidate = (base_dir / ref).resolve()
    if candidate.suffix.lower() not in ALLOWED_IMG_EXTS or not candidate.is_file():
        return None
    try:
        candidate.relative_to(project_root.resolve())
    except ValueError:
        return None
    return candidate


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

    def draw_single_figure(self, img_path: Path, caption: str, usable_w: float = 178.0, max_h: float = 102.0) -> None:
        dims = get_image_size(img_path)
        if not dims:
            return
        px_w, px_h = dims
        aspect = px_w / px_h

        # Compute fit dimensions inside card
        pad = 2.5
        inner_max_w = usable_w - pad * 2
        draw_w = inner_max_w
        draw_h = draw_w / aspect
        if draw_h > max_h:
            draw_h = max_h
            draw_w = draw_h * aspect

        total_block_h = draw_h + pad * 2 + 9.0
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

        self.set_xy(box_x, box_y + box_h + 1.5)
        self.set_font(self.font_family_name, "B", 8.5)
        self.set_text_color(*C_MUTED)
        self.multi_cell(usable_w, 4.5, self.clean(caption), align="C")
        self.set_fill_color(*C_WHITE)
        self.ln(3.5)

    def draw_portrait_pair(self, pair: list[tuple[Path, str]], usable_w: float = 178.0, max_h: float = 112.0) -> None:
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
        total_block_h = box_h + 10.0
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

            self.set_xy(bx, top_y + box_h + 1.5)
            self.set_font(self.font_family_name, "B", 8.5)
            self.set_text_color(*C_MUTED)
            self.multi_cell(col_w, 4.5, self.clean(caption), align="C")

        self.set_y(top_y + box_h + 9.5)
        self.set_fill_color(*C_WHITE)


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

        # H1
        if stripped.startswith("# ") and not stripped.startswith("## "):
            title = strip_md_inline(stripped[2:])
            i += 1
            continue

        # H2
        if stripped.startswith("## "):
            blocks.append({"type": "h2", "text": stripped[3:].strip()})
            i += 1
            continue

        # H3
        if stripped.startswith("### "):
            blocks.append({"type": "h3", "text": stripped[4:].strip()})
            i += 1
            continue

        # Standalone Markdown image ![Caption](path)
        m_img = IMG_LINE_RE.match(stripped)
        if m_img:
            blocks.append({"type": "image", "alt": m_img.group(1).strip(), "src": m_img.group(2).strip()})
            i += 1
            continue

        # Markdown Table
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

        # Bullet list
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            blocks.append({"type": "list", "items": items})
            continue

        # Paragraph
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
    screenshots_dir: Path | None = None,
    include_gallery: bool = True,
) -> tuple[int, int]:
    md_text = md_path.read_text(encoding="utf-8")
    title, blocks = parse_markdown_blocks(md_text)
    base_dir = md_path.parent
    project_root = base_dir.parent if base_dir.name.lower() == "docs" else base_dir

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

    # Automatic Screenshots Appendix (for any screenshots not already embedded inline)
    if include_gallery:
        shots_dir = screenshots_dir if screenshots_dir else (base_dir / "screenshots")
        if shots_dir.exists() and shots_dir.is_dir():
            candidates = sorted(
                p.resolve()
                for p in shots_dir.iterdir()
                if p.is_file() and p.suffix.lower() in ALLOWED_IMG_EXTS and p.resolve() not in embedded_images
            )
            # Enforce project root containment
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
                pdf.draw_h2("Lampiran: Tampilan Antarmuka Aplikasi (UI Screenshots)", usable_w)
                pdf.set_x(16)
                pdf.set_font(pdf.font_family_name, "", 9.2)
                pdf.set_text_color(*C_MUTED)
                pdf.multi_cell(
                    usable_w,
                    5.0,
                    pdf.clean(
                        "Tangkapan layar berikut menunjukkan implementasi antarmuka aplikasi aktual "
                        "yang telah dibangun sesuai keputusan desain dan aturan bisnis pada BRD ini."
                    ),
                )
                pdf.ln(3)

                fig_num = 1
                for img_path, cap in landscape:
                    pdf.draw_single_figure(img_path, f"Gambar {fig_num} — {cap}", usable_w, max_h=96.0)
                    embedded_images.add(img_path)
                    fig_num += 1

                for idx in range(0, len(portrait), 2):
                    chunk = portrait[idx : idx + 2]
                    labeled = []
                    for img_path, cap in chunk:
                        labeled.append((img_path, f"Gambar {fig_num} — {cap} (Mobile)"))
                        embedded_images.add(img_path)
                        fig_num += 1
                    pdf.draw_portrait_pair(labeled, usable_w, max_h=112.0)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return pdf.page_no(), len(embedded_images)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate polished BRD PDF with UI screenshots from docs/brd-clarified.md.")
    parser.add_argument("--brd", required=True, help="Path to docs/brd-clarified.md")
    parser.add_argument("--out", required=True, help="Output PDF path (e.g., docs/brd-final.pdf)")
    parser.add_argument("--screenshots", default=None, help="Optional directory containing application screenshots (defaults to docs/screenshots if present)")
    parser.add_argument("--no-screenshots", action="store_true", help="Disable automatic screenshot appendix")
    args = parser.parse_args()

    brd_path = Path(args.brd).resolve()
    if not brd_path.exists():
        raise SystemExit(f"Error: BRD markdown file not found: {brd_path}")

    shots_dir = Path(args.screenshots).resolve() if args.screenshots else None
    out_path = Path(args.out).resolve()
    pages, img_count = render_brd_pdf(
        brd_path,
        out_path,
        screenshots_dir=shots_dir,
        include_gallery=not args.no_screenshots,
    )
    print(f"Generated BRD PDF ({pages} pages, {img_count} screenshots) -> {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
