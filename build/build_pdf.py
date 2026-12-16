import re
from pathlib import Path
from fpdf import FPDF
from fpdf.fonts import FontFace
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS_DIR = ROOT / "chapters"
CHEAT_SHEET_PATH = ROOT / "build" / "cheat_sheet.md"
DIST_DIR = ROOT / "dist"
DIST_DIR.mkdir(parents=True, exist_ok=True)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONT_SANS = FONT_DIR / "DejaVuSans.ttf"
FONT_SANS_B = FONT_DIR / "DejaVuSans-Bold.ttf"
FONT_SANS_I = FONT_DIR / "DejaVuSans-Oblique.ttf"
FONT_SANS_BI = FONT_DIR / "DejaVuSans-BoldOblique.ttf"
FONT_MONO = FONT_DIR / "DejaVuSansMono.ttf"
FONT_MONO_B = FONT_DIR / "DejaVuSansMono-Bold.ttf"

FENCE_BT = chr(96) * 3
FENCE_TD = "~" * 3

BADGE_COLORS = {
    "LOW": (21, 128, 61),
    "MODERATE": (180, 83, 9),
    "HIGH": (194, 65, 12),
    "CRITICAL": (185, 28, 28),
}

MARGIN = 18.0
SPAN_RE = re.compile(r"(\*\*[^*\n]+?\*\*|`[^`\n]+?`|\*(?!\s)[^*\n]+?(?<!\s)\*)")
CODE_INNER_RE = re.compile(r"(`[^`\n]+?`)")
BADGE_RE = re.compile(r"`?\[(LOW|MODERATE|HIGH|CRITICAL)\]`?")


def is_fence(line):
    return line.startswith(FENCE_BT) or line.startswith(FENCE_TD)


def _split_inner_code(base_style, text):
    out = []
    pos = 0
    for m in CODE_INNER_RE.finditer(text):
        if m.start() > pos:
            out.append((base_style, text[pos:m.start()]))
        out.append((f"{base_style}_code", m.group(1)[1:-1]))
        pos = m.end()
    if pos < len(text):
        out.append((base_style, text[pos:]))
    return out


def parse_inline_spans(text):
    tokens = []
    pos = 0
    for m in SPAN_RE.finditer(text):
        if m.start() > pos:
            tokens.append(("normal", text[pos:m.start()]))
        raw = m.group(0)
        if raw.startswith("**") and raw.endswith("**"):
            tokens.extend(_split_inner_code("bold", raw[2:-2]))
        elif raw.startswith("`") and raw.endswith("`"):
            tokens.append(("code", raw[1:-1]))
        elif raw.startswith("*") and raw.endswith("*"):
            tokens.extend(_split_inner_code("italic", raw[1:-1]))
        pos = m.end()
    if pos < len(text):
        tokens.append(("normal", text[pos:]))
    return tokens


class ManualPDF(FPDF):
    def __init__(self, doc_title="The Terminal Bible — Edition 1.0"):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.doc_title = doc_title
        self.current_section = "Frontmatter"
        self.is_cover = False
        self.alias_nb_pages()
        self.set_margins(MARGIN, MARGIN, MARGIN)
        self.set_auto_page_break(auto=True, margin=18)
        self._register_fonts()

    def _register_fonts(self):
        self.add_font("DejaVu", "", str(FONT_SANS))
        self.add_font("DejaVu", "B", str(FONT_SANS_B))
        self.add_font("DejaVu", "I", str(FONT_SANS_I if FONT_SANS_I.exists() else FONT_SANS))
        self.add_font("DejaVu", "BI", str(FONT_SANS_BI if FONT_SANS_BI.exists() else FONT_SANS_B))
        self.add_font("DejaVuMono", "", str(FONT_MONO))
        self.add_font("DejaVuMono", "B", str(FONT_MONO_B if FONT_MONO_B.exists() else FONT_MONO))

    def header(self):
        if self.is_cover or self.page_no() == 1:
            return
        self.set_left_margin(MARGIN)
        self.set_xy(MARGIN, 9)
        self.set_font("DejaVu", "B", 7.5)
        self.set_text_color(100, 116, 139)
        self.cell(90, 5, self.doc_title, align="L")
        self.set_font("DejaVu", "", 7.5)
        self.cell(0, 5, self.current_section[:55], align="R")
        self.set_draw_color(203, 213, 225)
        self.set_line_width(0.25)
        self.line(MARGIN, 14.5, self.w - MARGIN, 14.5)
        self.set_xy(MARGIN, MARGIN)

    def footer(self):
        if self.is_cover or self.page_no() == 1:
            return
        self.set_left_margin(MARGIN)
        self.set_y(-13)
        self.set_draw_color(203, 213, 225)
        self.set_line_width(0.25)
        self.line(MARGIN, self.h - 14.5, self.w - MARGIN, self.h - 14.5)
        self.set_font("DejaVu", "", 7.5)
        self.set_text_color(100, 116, 139)
        self.cell(110, 5, "Linux / POSIX & Windows Field Manual  |  michaelverse381.gumroad.com", align="L")
        self.cell(0, 5, f"Page {self.page_no()} of {{nb}}", align="R")

    def draw_cover_page(self, title, subtitle, edition_tag, bullets):
        self.is_cover = True
        self.add_page()
        self.set_fill_color(11, 17, 32)
        self.rect(0, 0, self.w, self.h, style="F")
        self.set_fill_color(16, 185, 129)
        self.rect(0, 0, 7, self.h, style="F")

        self.set_xy(22, 34)
        self.set_fill_color(30, 41, 59)
        self.set_draw_color(56, 189, 248)
        self.set_line_width(0.4)
        self.set_font("DejaVuMono", "B", 9.5)
        self.set_text_color(56, 189, 248)
        self.cell(92, 8, f"  {edition_tag}", border=1, fill=True)

        self.set_xy(22, 54)
        self.set_font("DejaVu", "B", 30)
        self.set_text_color(248, 250, 252)
        self.multi_cell(165, 13.5, title)

        self.ln(4)
        self.set_x(22)
        self.set_font("DejaVu", "", 13)
        self.set_text_color(148, 163, 184)
        self.multi_cell(165, 7, subtitle)

        self.ln(8)
        self.set_draw_color(16, 185, 129)
        self.set_line_width(1.0)
        self.line(22, self.get_y(), 86, self.get_y())

        self.ln(12)
        box_y = self.get_y()
        self.set_fill_color(15, 23, 42)
        self.set_draw_color(51, 65, 85)
        self.set_line_width(0.35)
        self.rect(22, box_y, 165, 66, style="FD")

        self.set_xy(28, box_y + 7)
        self.set_font("DejaVuMono", "B", 9)
        self.set_text_color(16, 185, 129)
        self.cell(0, 6, "$ scope --verify --risk-badged")
        self.ln(9)
        for b in bullets:
            self.set_x(28)
            self.set_font("DejaVu", "", 9.8)
            self.set_text_color(226, 232, 240)
            self.multi_cell(153, 6.2, f"-  {b}")
            self.ln(1.5)

        self.set_xy(22, 265)
        self.set_font("DejaVuMono", "", 9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 6, "michaelverse381.gumroad.com  |  Empirical Systems Reference")
        self.is_cover = False

    def draw_badge(self, level):
        color = BADGE_COLORS.get(level, (71, 85, 105))
        self.set_font("DejaVuMono", "B", 7.5)
        label = f" {level} "
        w = self.get_string_width(label) + 2.5
        x = self.get_x()
        y = self.get_y() + 0.6
        self.set_fill_color(*color)
        self.set_text_color(255, 255, 255)
        self.rect(x, y, w, 4.4, style="F")
        self.set_xy(x, y + 0.2)
        self.cell(w, 4.0, label, align="C")
        self.set_xy(x + w + 2.0, y - 0.6)
        self.set_fill_color(255, 255, 255)

    def write_rich_text(self, text, indent=MARGIN, font_size=9.5, line_h=5.2):
        m = BADGE_RE.match(text.strip())
        self.set_left_margin(indent)
        self.set_x(indent)
        if m:
            self.draw_badge(m.group(1))
            text = text.strip()[m.end():].lstrip()
        parts = BADGE_RE.split(text)
        for idx, chunk in enumerate(parts):
            if idx % 2 == 1:
                self.set_font("DejaVuMono", "B", font_size - 1.0)
                self.set_text_color(*BADGE_COLORS.get(chunk, (71, 85, 105)))
                self.write(line_h, f"[{chunk}]")
                continue
            for style, seg in parse_inline_spans(chunk):
                if not seg:
                    continue
                if style == "bold":
                    self.set_font("DejaVu", "B", font_size)
                    self.set_text_color(15, 23, 42)
                elif style == "bold_code":
                    self.set_font("DejaVuMono", "B", font_size - 0.8)
                    self.set_text_color(15, 82, 138)
                elif style == "italic":
                    self.set_font("DejaVu", "I", font_size)
                    self.set_text_color(51, 65, 85)
                elif style == "italic_code":
                    self.set_font("DejaVuMono", "", font_size - 0.8)
                    self.set_text_color(15, 82, 138)
                elif style == "code":
                    self.set_font("DejaVuMono", "", font_size - 0.8)
                    self.set_text_color(15, 82, 138)
                else:
                    self.set_font("DejaVu", "", font_size)
                    self.set_text_color(30, 41, 59)
                self.write(line_h, seg)
        self.ln(line_h + 1.4)
        self.set_left_margin(MARGIN)
        self.set_x(MARGIN)

    def render_code_block(self, lang, lines):
        if not lines:
            return
        line_h = 4.2
        pad_y = 3.0
        tag = (lang or "TEXT").upper()
        block_h = len(lines) * line_h + pad_y * 2 + 3.5
        if self.get_y() + min(block_h, 45) > self.h - 20:
            self.add_page()
        start_x = MARGIN
        box_w = self.w - 2 * MARGIN
        remaining = list(lines)
        first_chunk = True
        while remaining:
            avail_h = (self.h - 20) - self.get_y()
            max_lines = max(3, int((avail_h - pad_y * 2 - (3.5 if first_chunk else 0)) // line_h))
            chunk = remaining[:max_lines]
            remaining = remaining[max_lines:]
            h = len(chunk) * line_h + pad_y * 2 + (3.5 if first_chunk else 0)
            y0 = self.get_y()
            self.set_fill_color(15, 23, 42)
            self.set_draw_color(51, 65, 85)
            self.set_line_width(0.3)
            self.rect(start_x, y0, box_w, h, style="FD")
            if first_chunk:
                self.set_xy(start_x + box_w - 26, y0 + 1.4)
                self.set_font("DejaVuMono", "B", 6.8)
                self.set_text_color(56, 189, 248)
                self.cell(23, 3.5, tag, align="R")
            cy = y0 + pad_y + (3.2 if first_chunk else 0)
            self.set_font("DejaVuMono", "", 8.2)
            self.set_text_color(226, 232, 240)
            for ln in chunk:
                self.set_xy(start_x + 4, cy)
                self.cell(box_w - 8, line_h, ln[:84])
                cy += line_h
            self.set_xy(MARGIN, y0 + h + 2.5)
            first_chunk = False
            if remaining:
                self.add_page()
        self.set_fill_color(255, 255, 255)

    def render_table(self, rows):
        if len(rows) < 2:
            return
        ncols = len(rows[0])
        if ncols == 2:
            widths = (34, 66)
        elif ncols == 3:
            widths = (25, 35, 40)
        elif ncols == 4:
            widths = (23, 27, 27, 23)
        else:
            widths = tuple([100 // ncols] * ncols)

        self.set_fill_color(255, 255, 255)
        self.set_draw_color(203, 213, 225)
        self.set_line_width(0.25)
        self.set_font("DejaVu", "", 8.2)
        self.set_text_color(30, 41, 59)

        headings_style = FontFace(
            emphasis="BOLD",
            color=(255, 255, 255),
            fill_color=(15, 23, 42),
        )
        even_style = FontFace(color=(30, 41, 59), fill_color=(255, 255, 255))
        odd_style = FontFace(color=(30, 41, 59), fill_color=(241, 245, 249))

        with self.table(
            col_widths=widths,
            headings_style=headings_style,
            borders_layout="HORIZONTAL_LINES",
            cell_fill_mode="NONE",
            line_height=4.6,
            padding=2.2,
        ) as table:
            for r_idx, r in enumerate(rows):
                row_style = None if r_idx == 0 else (even_style if r_idx % 2 == 1 else odd_style)
                row = table.row(style=row_style) if row_style else table.row()
                for c in r[:ncols]:
                    clean = c.replace(chr(96), "").replace("**", "")
                    row.cell(clean)
        self.set_fill_color(255, 255, 255)
        self.ln(3.5)


def parse_table_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render_markdown_file(pdf, md_text, is_first_content=False):
    lines = md_text.splitlines()
    i = 0
    in_code = False
    code_lang = ""
    code_lines = []
    para_buf = []

    def flush_para():
        if para_buf:
            pdf.write_rich_text(" ".join(para_buf), indent=MARGIN)
            para_buf.clear()

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if in_code:
            if is_fence(stripped):
                pdf.render_code_block(code_lang, code_lines)
                in_code = False
                code_lang = ""
                code_lines = []
            else:
                code_lines.append(raw.rstrip("\n"))
            i += 1
            continue

        if is_fence(stripped):
            flush_para()
            in_code = True
            code_lang = stripped[3:].strip()
            code_lines = []
            i += 1
            continue

        if not stripped:
            flush_para()
            i += 1
            continue

        if stripped == "---":
            flush_para()
            y = pdf.get_y() + 1.5
            pdf.set_draw_color(203, 213, 225)
            pdf.set_line_width(0.3)
            pdf.line(MARGIN, y, pdf.w - MARGIN, y)
            pdf.set_y(y + 3.5)
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            flush_para()
            header = parse_table_row(stripped)
            i += 2
            trows = [header]
            while i < len(lines) and lines[i].strip().startswith("|"):
                trows.append(parse_table_row(lines[i]))
                i += 1
            pdf.render_table(trows)
            continue

        if stripped.startswith("# "):
            flush_para()
            title = stripped[2:].strip().replace(chr(96), "")
            pdf.current_section = title
            if not is_first_content:
                pdf.add_page()
            is_first_content = False
            pdf.start_section(title, level=0)
            pdf.set_font("DejaVu", "B", 16.5)
            pdf.set_text_color(11, 17, 32)
            pdf.multi_cell(0, 7.5, title)
            pdf.set_draw_color(16, 185, 129)
            pdf.set_line_width(0.8)
            pdf.line(MARGIN, pdf.get_y() + 1.5, MARGIN + 45, pdf.get_y() + 1.5)
            pdf.ln(5.5)
            i += 1
            continue

        if stripped.startswith("## "):
            flush_para()
            sub = stripped[3:].strip().replace(chr(96), "")
            if pdf.get_y() > pdf.h - 38:
                pdf.add_page()
            pdf.ln(2)
            pdf.start_section(sub, level=1)
            pdf.set_font("DejaVu", "B", 12.5)
            pdf.set_text_color(15, 23, 42)
            pdf.multi_cell(0, 6.2, sub)
            pdf.ln(1.5)
            i += 1
            continue

        if stripped.startswith("### "):
            flush_para()
            sub3 = stripped[4:].strip().replace(chr(96), "")
            if pdf.get_y() > pdf.h - 32:
                pdf.add_page()
            pdf.ln(1)
            pdf.set_font("DejaVu", "B", 10.5)
            pdf.set_text_color(3, 105, 161)
            pdf.multi_cell(0, 5.5, sub3)
            pdf.ln(1.0)
            i += 1
            continue

        m_num = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        m_bul = re.match(r"^[-*]\s+(.*)$", stripped)
        if m_num or m_bul:
            flush_para()
            prefix = f"{m_num.group(1)}." if m_num else "-"
            body = m_num.group(2) if m_num else m_bul.group(1)
            i += 1
            while i < len(lines):
                nxt = lines[i]
                ns = nxt.strip()
                if not ns or ns.startswith(("#", "|", "---")) or is_fence(ns) or re.match(r"^(\d+\.|[-*])\s+", ns):
                    break
                if nxt.startswith("  "):
                    body += " " + ns
                    i += 1
                else:
                    break
            pdf.set_font("DejaVu", "B", 9.5)
            pdf.set_text_color(16, 185, 129)
            pdf.set_x(MARGIN + 2)
            pdf.cell(6, 5.2, prefix)
            pdf.write_rich_text(body, indent=MARGIN + 8)
            continue

        para_buf.append(stripped)
        i += 1

    flush_para()


def build_flagship_book():
    pdf = ManualPDF("The Terminal Bible — Edition 1.0")
    pdf.draw_cover_page(
        title="THE TERMINAL BIBLE",
        subtitle="Core Field Manual: CLI Execution, Process Forensics, Permissions, Streams & Live Incident Triage",
        edition_tag="EDITION 1.0  |  FIELD MANUAL",
        bullets=[
            "Linux / POSIX (Bash, Zsh, sh) vs. Windows (PowerShell 5.1/7+, CMD)",
            "Every command tagged: [LOW], [MODERATE], [HIGH], or [CRITICAL]",
            "6 Chapters + 5 Live Incident Playbooks + Instant Desk Reference",
            "Empirical honesty standard: zero fabricated outputs or flags",
        ],
    )
    chapter_files = sorted(CHAPTERS_DIR.glob("*.md"))
    pdf.add_page()
    for idx, ch in enumerate(chapter_files):
        text = ch.read_text(encoding="utf-8")
        render_markdown_file(pdf, text, is_first_content=(idx == 0))
    out_path = DIST_DIR / "The-Terminal-Bible-Edition-1.0.pdf"
    pdf.output(str(out_path))
    print(f"Built flagship PDF: {out_path} ({out_path.stat().st_size} bytes)")


def build_cheat_sheet():
    pdf = ManualPDF("12 Terminal Traps — Free Field Cheat Sheet")
    pdf.draw_cover_page(
        title="12 TERMINAL TRAPS",
        subtitle="Quick-Reference Cheat Sheet: High-Frequency Linux & Windows CLI Traps (Excerpt from Edition 1.0)",
        edition_tag="FREE FIELD EXCERPT  |  0+ PWYW",
        bullets=[
            "Why which, setx, and 2>&1 > file silently break systems",
            "How deleted files keep eating GBs of disk (lsof +L1)",
            "Risk-badged fixes for Bash, Zsh, PowerShell & CMD",
            "Full 6-chapter Edition 1.0 at michaelverse381.gumroad.com",
        ],
    )
    pdf.add_page()
    text = CHEAT_SHEET_PATH.read_text(encoding="utf-8")
    render_markdown_file(pdf, text, is_first_content=True)
    out_path = DIST_DIR / "Terminal-Traps-Cheat-Sheet-Free.pdf"
    pdf.output(str(out_path))
    print(f"Built cheat sheet PDF: {out_path} ({out_path.stat().st_size} bytes)")


def build_cover_png(filename, badge, title_lines, sub_lines, accent_rgb):
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), (11, 17, 32))
    draw = ImageDraw.Draw(img)

    for gx in range(0, W, 64):
        draw.line([(gx, 0), (gx, H)], fill=(18, 28, 48), width=1)
    for gy in range(0, H, 64):
        draw.line([(0, gy), (W, gy)], fill=(18, 28, 48), width=1)

    draw.rectangle([(0, 0), (18, H)], fill=accent_rgb)

    f_badge = ImageFont.truetype(str(FONT_MONO_B), 24)
    f_title = ImageFont.truetype(str(FONT_SANS_B), 68)
    f_sub = ImageFont.truetype(str(FONT_SANS), 25)
    f_term = ImageFont.truetype(str(FONT_MONO), 20)
    f_term_b = ImageFont.truetype(str(FONT_MONO_B), 20)

    draw.rounded_rectangle([(64, 70), (520, 120)], radius=8, fill=(22, 33, 56), outline=accent_rgb, width=2)
    draw.text((84, 82), badge, font=f_badge, fill=accent_rgb)

    ty = 160
    for line in title_lines:
        draw.text((64, ty), line, font=f_title, fill=(248, 250, 252))
        ty += 82

    sy = ty + 20
    for sline in sub_lines:
        draw.text((64, sy), sline, font=f_sub, fill=(148, 163, 184))
        sy += 34

    draw.text((64, 625), "LINUX / POSIX  |  POWERSHELL  |  CMD", font=f_badge, fill=accent_rgb)

    tx0, ty0, tx1, ty1 = 760, 120, 1215, 595
    draw.rounded_rectangle([(tx0, ty0), (tx1, ty1)], radius=14, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
    draw.rounded_rectangle([(tx0, ty0), (tx1, ty0 + 44)], radius=14, fill=(30, 41, 59))
    draw.rectangle([(tx0, ty0 + 28), (tx1, ty0 + 44)], fill=(30, 41, 59))
    for i, c in enumerate([(239, 68, 68), (245, 158, 11), (16, 185, 129)]):
        cx = tx0 + 22 + i * 24
        draw.ellipse([(cx, ty0 + 15), (cx + 12, ty0 + 27)], fill=c)

    lines = [
        ("$ type -a python3", (56, 189, 248)),
        ("[LOW] Inspect exact resolution", (148, 163, 184)),
        ("", (0, 0, 0)),
        ("$ sudo lsof +L1", (56, 189, 248)),
        ("[LOW] Deleted open disk hogs", (148, 163, 184)),
        ("", (0, 0, 0)),
        ("PS> Get-Command -All curl", (16, 185, 129)),
        ("[MODERATE] Check alias shadow", (148, 163, 184)),
        ("", (0, 0, 0)),
        ("CMD> setx PATH ...", (248, 113, 113)),
        ("[CRITICAL] 1024-char truncation!", (248, 113, 113)),
    ]
    ly = ty0 + 70
    for txt, col in lines:
        if txt:
            draw.text((tx0 + 26, ly), txt, font=f_term_b if "[CRITICAL]" in txt else f_term, fill=col)
        ly += 39

    out = DIST_DIR / filename
    img.save(out, format="PNG")
    print(f"Built cover: {out}")


if __name__ == "__main__":
    build_flagship_book()
    build_cheat_sheet()
    build_cover_png(
        "gumroad-cover-1280x720.png",
        "EDITION 1.0  |  FIELD MANUAL",
        ["THE TERMINAL", "BIBLE"],
        ["CLI Execution, Process Forensics,", "Permissions, Streams & Incident Playbooks"],
        (16, 185, 129),
    )
    build_cover_png(
        "cheat-sheet-cover-1280x720.png",
        "FREE EXCERPT  |  CHEAT SHEET",
        ["12 TERMINAL", "TRAPS"],
        ["High-Frequency Linux & Windows", "CLI Traps + Risk-Badged Fixes"],
        (56, 189, 248),
    )
