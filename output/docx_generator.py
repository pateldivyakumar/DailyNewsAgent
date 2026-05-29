"""
DOCX Generator — Premium Edition
Creates a beautifully designed Word document with the daily news report.
Features: colored table cards, shaded headers, statistics dashboard, modern typography.
"""
import logging
from datetime import datetime
from pathlib import Path
from copy import deepcopy

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

logger = logging.getLogger(__name__)

# Import from parent
try:
    from sources.rss_fetcher import Article
except ImportError:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from sources.rss_fetcher import Article


# ═══════════════════════════════════════════════════════════════
# Category Design System
# ═══════════════════════════════════════════════════════════════
CATEGORY_CONFIG = {
    "Technology": {
        "icon": "TECH",
        "color": RGBColor(41, 98, 255),        # Vibrant Blue
        "light": "D6E4FF",                      # Light blue bg
        "dark": "1A3A8F",                       # Dark blue
        "accent": "2962FF",
        "gradient_start": "E8EEFF",
        "gradient_end": "D6E4FF",
    },
    "Business": {
        "icon": "BIZ",
        "color": RGBColor(0, 150, 80),          # Rich Green
        "light": "D4EDDA",                      # Light green bg
        "dark": "0D5E30",
        "accent": "009650",
        "gradient_start": "E8F5E9",
        "gradient_end": "D4EDDA",
    },
    "Financial Markets": {
        "icon": "MKT",
        "color": RGBColor(230, 126, 0),         # Rich Orange
        "light": "FFF3E0",                      # Light orange bg
        "dark": "8F4E00",
        "accent": "E67E00",
        "gradient_start": "FFF8E1",
        "gradient_end": "FFF3E0",
    },
    "Politics": {
        "icon": "GOV",
        "color": RGBColor(142, 36, 170),        # Rich Purple
        "light": "F3E5F5",                      # Light purple bg
        "dark": "5C1070",
        "accent": "8E24AA",
        "gradient_start": "F8EAF6",
        "gradient_end": "F3E5F5",
    },
}


def _set_cell_shading(cell, color_hex: str):
    """Apply background shading to a table cell."""
    shading = parse_xml(
        f'<w:shd {nsdecls("w")} w:fill="{color_hex}" w:val="clear"/>'
    )
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_border(cell, side: str, color: str, size: str = "8", style: str = "single"):
    """Set a border on a specific side of a cell."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = parse_xml(f'<w:tcBorders {nsdecls("w")}/>')
        tcPr.append(borders)

    border_el = parse_xml(
        f'<w:{side} {nsdecls("w")} w:val="{style}" w:sz="{size}" '
        f'w:space="0" w:color="{color}"/>'
    )
    existing = borders.find(qn(f"w:{side}"))
    if existing is not None:
        borders.remove(existing)
    borders.append(border_el)


def _set_all_cell_borders(cell, color: str, size: str = "4"):
    """Set borders on all sides of a cell."""
    for side in ("top", "bottom", "left", "right"):
        _set_cell_border(cell, side, color, size)


def _remove_table_borders(table):
    """Remove all borders from a table."""
    tbl = table._tbl
    tblPr = tbl.tblPr if tbl.tblPr is not None else parse_xml(f'<w:tblPr {nsdecls("w")}/>')
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'</w:tblBorders>'
    )
    existing = tblPr.find(qn("w:tblBorders"))
    if existing is not None:
        tblPr.remove(existing)
    tblPr.append(borders)


def _set_cell_margins(cell, top=0, bottom=0, left=100, right=100):
    """Set cell margins in twentieths of a point."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    margins = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'  <w:top w:w="{top}" w:type="dxa"/>'
        f'  <w:left w:w="{left}" w:type="dxa"/>'
        f'  <w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'  <w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    existing = tcPr.find(qn("w:tcMar"))
    if existing is not None:
        tcPr.remove(existing)
    tcPr.append(margins)


def _format_time_ago(published: datetime) -> str:
    """Format a datetime as a relative time string."""
    if not published:
        return "Recently"
    from datetime import timezone
    now = datetime.now(timezone.utc)
    diff = now - published
    hours = diff.total_seconds() / 3600
    if hours < 1:
        minutes = int(diff.total_seconds() / 60)
        return f"{max(minutes, 1)} min ago"
    elif hours < 24:
        return f"{int(hours)}h ago"
    elif hours < 48:
        return "Yesterday"
    else:
        return published.strftime("%b %d")


def _add_hyperlink(paragraph, url: str, text: str, color: str = "2962FF",
                   font_size: str = "18", bold: bool = False):
    """
    Add a clickable hyperlink to a paragraph.

    Args:
        paragraph: The paragraph to add the hyperlink to
        url: The URL to link to
        text: The display text for the link
        color: Hex color for the link text
        font_size: Font size in half-points (e.g. "18" = 9pt, "20" = 10pt, "24" = 12pt)
        bold: Whether to bold the link text
    """
    if not text:
        return
    try:
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        part = paragraph.part
        r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)

        hyperlink = parse_xml(
            f'<w:hyperlink {nsdecls("w", "r")} r:id="{r_id}"/>'
        )

        new_run = parse_xml(
            f'<w:r {nsdecls("w")}>'
            f'  <w:rPr>'
            f'    <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>'
            f'    <w:color w:val="{color}"/>'
            f'    <w:sz w:val="{font_size}"/>'
            f'    <w:u w:val="single"/>'
            f'{"    <w:b/>" if bold else ""}'
            f'  </w:rPr>'
            f'</w:r>'
        )

        # Add text element
        t = parse_xml(f'<w:t {nsdecls("w")} xml:space="preserve">{_escape_xml(text)}</w:t>')
        new_run.append(t)
        hyperlink.append(new_run)
        paragraph._element.append(hyperlink)
    except Exception as e:
        # Fallback: plain styled text
        run = paragraph.add_run(text)
        run.font.color.rgb = RGBColor(41, 98, 255)
        run.font.underline = True
        run.font.size = Pt(9)


def _escape_xml(text: str) -> str:
    """Escape special XML characters."""
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&apos;"))


# ═══════════════════════════════════════════════════════════════
# COVER PAGE
# ═══════════════════════════════════════════════════════════════
def _add_cover_page(doc: Document, date: datetime, total_articles: int,
                    categories_data: dict[str, list]):
    """Create a premium cover page with stats dashboard."""

    # ── Dark header banner (table-based) ──
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    _remove_table_borders(banner)
    cell = banner.cell(0, 0)
    _set_cell_shading(cell, "1A1A2E")
    _set_cell_margins(cell, top=400, bottom=400, left=300, right=300)

    # Title in banner
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("DAILY GLOBAL NEWS BRIEFING")
    run.font.size = Pt(26)
    run.font.bold = True
    run.font.color.rgb = RGBColor(255, 255, 255)
    run.font.name = "Calibri"

    # Subtitle
    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = p2.add_run(date.strftime("%A, %B %d, %Y"))
    run2.font.size = Pt(14)
    run2.font.color.rgb = RGBColor(160, 170, 210)
    run2.font.name = "Calibri"

    # Article count badge
    p3 = cell.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.paragraph_format.space_before = Pt(8)
    run3 = p3.add_run(f"TOP {total_articles} STORIES")
    run3.font.size = Pt(12)
    run3.font.color.rgb = RGBColor(120, 140, 200)
    run3.font.name = "Calibri"
    run3.font.bold = True

    doc.add_paragraph("")  # spacer

    # ── Stats Dashboard (4 colored cards) ──
    stats_table = doc.add_table(rows=1, cols=4)
    stats_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _remove_table_borders(stats_table)

    for idx, (category, articles) in enumerate(categories_data.items()):
        config = CATEGORY_CONFIG.get(category, {})
        cell = stats_table.cell(0, idx)
        _set_cell_shading(cell, config.get("light", "F0F0F0"))
        _set_cell_margins(cell, top=200, bottom=200, left=150, right=150)

        # Colored left border accent
        _set_cell_border(cell, "left", config.get("accent", "333333"), "24", "single")
        _set_cell_border(cell, "top", config.get("light", "F0F0F0"), "4", "single")
        _set_cell_border(cell, "bottom", config.get("light", "F0F0F0"), "4", "single")
        _set_cell_border(cell, "right", config.get("light", "F0F0F0"), "4", "single")

        # Count number
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(str(len(articles)))
        run.font.size = Pt(28)
        run.font.bold = True
        run.font.color.rgb = config.get("color", RGBColor(0, 0, 0))
        run.font.name = "Calibri"

        # Category label
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Shorten "Financial Markets" to "Markets" for the card
        label = "Markets" if category == "Financial Markets" else category
        run2 = p2.add_run(label.upper())
        run2.font.size = Pt(8)
        run2.font.bold = True
        run2.font.color.rgb = RGBColor(100, 100, 100)
        run2.font.name = "Calibri"

    doc.add_paragraph("")  # spacer

    # ── Source highlights ──
    highlight_table = doc.add_table(rows=1, cols=1)
    highlight_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _remove_table_borders(highlight_table)
    cell = highlight_table.cell(0, 0)
    _set_cell_shading(cell, "F8F9FA")
    _set_cell_margins(cell, top=200, bottom=200, left=300, right=300)
    _set_all_cell_borders(cell, "E0E0E0", "4")

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("CURATED FROM 36+ PREMIUM SOURCES")
    run.font.size = Pt(9)
    run.font.bold = True
    run.font.color.rgb = RGBColor(130, 130, 130)
    run.font.name = "Calibri"
    run.font.letter_spacing = Pt(1.5)

    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sources_text = "BBC  |  Bloomberg  |  Financial Times  |  The Guardian  |  CNBC  |  TechCrunch  |  Wired  |  Politico"
    run2 = p2.add_run(sources_text)
    run2.font.size = Pt(9)
    run2.font.color.rgb = RGBColor(150, 150, 150)
    run2.font.name = "Calibri"

    doc.add_page_break()


# ═══════════════════════════════════════════════════════════════
# TABLE OF CONTENTS
# ═══════════════════════════════════════════════════════════════
def _add_table_of_contents(doc: Document, categories_data: dict[str, list]):
    """Add a styled table of contents with category cards."""

    # Section title
    title_table = doc.add_table(rows=1, cols=1)
    _remove_table_borders(title_table)
    cell = title_table.cell(0, 0)
    _set_cell_shading(cell, "1A1A2E")
    _set_cell_margins(cell, top=200, bottom=200, left=300, right=300)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run("TABLE OF CONTENTS")
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.color.rgb = RGBColor(255, 255, 255)
    run.font.name = "Calibri"

    doc.add_paragraph("")  # spacer

    # Category entries as cards
    article_num = 1
    for category, articles in categories_data.items():
        config = CATEGORY_CONFIG.get(category, {})

        toc_card = doc.add_table(rows=1, cols=3)
        _remove_table_borders(toc_card)
        toc_card.alignment = WD_TABLE_ALIGNMENT.CENTER

        # Column widths
        toc_card.columns[0].width = Cm(2.0)
        toc_card.columns[1].width = Cm(10.0)
        toc_card.columns[2].width = Cm(4.0)

        # Left: colored icon badge
        icon_cell = toc_card.cell(0, 0)
        _set_cell_shading(icon_cell, config.get("accent", "333333"))
        _set_cell_margins(icon_cell, top=150, bottom=150, left=100, right=100)
        icon_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = icon_cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(config.get("icon", "NEWS"))
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = RGBColor(255, 255, 255)
        run.font.name = "Calibri"

        # Middle: category name + description
        mid_cell = toc_card.cell(0, 1)
        _set_cell_shading(mid_cell, config.get("light", "F5F5F5"))
        _set_cell_margins(mid_cell, top=150, bottom=150, left=200, right=100)
        mid_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = mid_cell.paragraphs[0]
        run = p.add_run(category.upper())
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = config.get("color", RGBColor(0, 0, 0))
        run.font.name = "Calibri"

        # Right: article range
        right_cell = toc_card.cell(0, 2)
        _set_cell_shading(right_cell, config.get("light", "F5F5F5"))
        _set_cell_margins(right_cell, top=150, bottom=150, left=100, right=200)
        right_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = right_cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run(f"Articles {article_num} - {article_num + len(articles) - 1}")
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(120, 120, 120)
        run.font.name = "Calibri"
        run.font.italic = True

        article_num += len(articles)

        # Small spacer between cards
        spacer = doc.add_paragraph("")
        spacer.paragraph_format.space_before = Pt(2)
        spacer.paragraph_format.space_after = Pt(2)

    doc.add_page_break()


# ═══════════════════════════════════════════════════════════════
# CATEGORY SECTIONS WITH ARTICLE CARDS
# ═══════════════════════════════════════════════════════════════
def _add_category_section(doc: Document, category: str,
                          articles: list[Article], start_num: int):
    """Add a category section with card-style article entries."""
    config = CATEGORY_CONFIG.get(category, {
        "icon": "NEWS", "color": RGBColor(0, 0, 0),
        "light": "F5F5F5", "dark": "333333", "accent": "333333",
    })

    # ── Category Header Banner ──
    header_table = doc.add_table(rows=1, cols=2)
    _remove_table_borders(header_table)
    header_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    header_table.columns[0].width = Cm(12.0)
    header_table.columns[1].width = Cm(4.0)

    # Left: Category name
    left_cell = header_table.cell(0, 0)
    _set_cell_shading(left_cell, config["accent"])
    _set_cell_margins(left_cell, top=200, bottom=200, left=300, right=100)
    left_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = left_cell.paragraphs[0]
    run = p.add_run(f"  {category.upper()}")
    run.font.size = Pt(18)
    run.font.bold = True
    run.font.color.rgb = RGBColor(255, 255, 255)
    run.font.name = "Calibri"

    # Right: Article count badge
    right_cell = header_table.cell(0, 1)
    _set_cell_shading(right_cell, config["dark"])
    _set_cell_margins(right_cell, top=200, bottom=200, left=100, right=200)
    right_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = right_cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"{start_num} - {start_num + len(articles) - 1}")
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = RGBColor(255, 255, 255)
    run.font.name = "Calibri"

    doc.add_paragraph("")  # spacer

    # ── Article Cards ──
    for i, article in enumerate(articles):
        num = start_num + i

        # Article card as a table
        card = doc.add_table(rows=1, cols=2)
        _remove_table_borders(card)
        card.alignment = WD_TABLE_ALIGNMENT.CENTER
        card.columns[0].width = Cm(1.5)
        card.columns[1].width = Cm(14.5)

        # Left column: number badge
        num_cell = card.cell(0, 0)
        _set_cell_shading(num_cell, config.get("light", "F5F5F5"))
        _set_cell_margins(num_cell, top=150, bottom=150, left=50, right=50)
        _set_cell_border(num_cell, "left", config["accent"], "18", "single")
        num_cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        p = num_cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f"#{num}")
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = config["color"]
        run.font.name = "Calibri"

        # Right column: article content
        content_cell = card.cell(0, 1)
        _set_cell_shading(content_cell, "FFFFFF")
        _set_cell_margins(content_cell, top=150, bottom=150, left=200, right=150)
        _set_cell_border(content_cell, "bottom", "E8E8E8", "6", "single")

        # Title — make it a clickable hyperlink if link exists
        p_title = content_cell.paragraphs[0]
        if article.link:
            _add_hyperlink(
                p_title, article.link, article.title,
                color="1A1A1A", font_size="24", bold=True
            )
        else:
            run = p_title.add_run(article.title)
            run.font.size = Pt(12)
            run.font.bold = True
            run.font.color.rgb = RGBColor(25, 25, 25)
            run.font.name = "Calibri"

        # Source + Time metadata line
        p_meta = content_cell.add_paragraph()
        p_meta.paragraph_format.space_before = Pt(4)
        p_meta.paragraph_format.space_after = Pt(4)
        time_str = _format_time_ago(article.published)

        # Source badge
        source_run = p_meta.add_run(f" {article.source} ")
        source_run.font.size = Pt(8)
        source_run.font.bold = True
        source_run.font.color.rgb = config["color"]
        source_run.font.name = "Calibri"

        sep_run = p_meta.add_run(f"   {time_str}")
        sep_run.font.size = Pt(9)
        sep_run.font.color.rgb = RGBColor(150, 150, 150)
        sep_run.font.name = "Calibri"

        # Description
        if article.description:
            p_desc = content_cell.add_paragraph()
            p_desc.paragraph_format.space_before = Pt(2)
            p_desc.paragraph_format.space_after = Pt(2)
            desc = article.description
            if len(desc) > 300:
                desc = desc[:297] + "..."
            run = p_desc.add_run(desc)
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(80, 80, 80)
            run.font.name = "Calibri"

        # "Read full article" clickable link
        if article.link:
            p_link = content_cell.add_paragraph()
            p_link.paragraph_format.space_before = Pt(4)
            p_link.paragraph_format.space_after = Pt(0)
            _add_hyperlink(
                p_link, article.link,
                "Read full article >",
                color=config["accent"],
                font_size="17",
                bold=True,
            )

        # Tiny spacer between cards
        spacer = doc.add_paragraph("")
        spacer.paragraph_format.space_before = Pt(1)
        spacer.paragraph_format.space_after = Pt(1)

    # Page break between categories
    doc.add_page_break()


# ═══════════════════════════════════════════════════════════════
# FOOTER
# ═══════════════════════════════════════════════════════════════
def _add_footer(doc: Document, total_articles: int):
    """Add a premium footer."""
    footer_table = doc.add_table(rows=1, cols=1)
    _remove_table_borders(footer_table)
    footer_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = footer_table.cell(0, 0)
    _set_cell_shading(cell, "1A1A2E")
    _set_cell_margins(cell, top=200, bottom=200, left=300, right=300)

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"DAILY NEWS AGENT")
    run.font.size = Pt(10)
    run.font.bold = True
    run.font.color.rgb = RGBColor(160, 170, 210)
    run.font.name = "Calibri"

    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = p2.add_run(
        f"{total_articles} articles curated from 36+ sources  |  "
        f"Generated {datetime.now().strftime('%Y-%m-%d at %H:%M')}"
    )
    run2.font.size = Pt(8)
    run2.font.color.rgb = RGBColor(120, 130, 170)
    run2.font.name = "Calibri"


# ═══════════════════════════════════════════════════════════════
# MAIN GENERATOR
# ═══════════════════════════════════════════════════════════════
def generate_report(categories_data: dict[str, list[Article]],
                    output_dir: Path) -> Path:
    """
    Generate the daily news report as a premium Word document.

    Args:
        categories_data: Dict mapping category name -> list of ranked articles
        output_dir: Directory to save the document

    Returns:
        Path to the generated .docx file
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = Document()

    # Set page margins
    for section in doc.sections:
        section.top_margin = Cm(1.5)
        section.bottom_margin = Cm(1.5)
        section.left_margin = Cm(1.8)
        section.right_margin = Cm(1.8)

    # Set default font
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.font.color.rgb = RGBColor(51, 51, 51)
    style.paragraph_format.space_after = Pt(4)
    style.paragraph_format.line_spacing = 1.1

    # Count total
    total = sum(len(arts) for arts in categories_data.values())

    # Build the document
    today = datetime.now()
    _add_cover_page(doc, today, total, categories_data)
    _add_table_of_contents(doc, categories_data)

    # Category sections
    article_num = 1
    for category, articles in categories_data.items():
        _add_category_section(doc, category, articles, article_num)
        article_num += len(articles)

    # Footer
    _add_footer(doc, total)

    # Save as .docx first (intermediate file)
    docx_filename = f"{today.strftime('%Y-%m-%d')}_Top{total}_News.docx"
    docx_filepath = output_dir / docx_filename
    doc.save(str(docx_filepath))

    # Convert to PDF
    pdf_filename = f"{today.strftime('%Y-%m-%d')}_Top{total}_News.pdf"
    pdf_filepath = output_dir / pdf_filename

    try:
        from docx2pdf import convert
        logger.info(f"   📄 Converting to PDF...")
        convert(str(docx_filepath), str(pdf_filepath))

        # Remove the intermediate .docx file
        docx_filepath.unlink(missing_ok=True)
        logger.info(f"\n📄 Report saved: {pdf_filepath}")
        logger.info(f"   📊 {total} articles across {len(categories_data)} categories")
        return pdf_filepath

    except Exception as e:
        logger.warning(f"   ⚠️  PDF conversion failed ({e}), keeping .docx")
        logger.info(f"\n📄 Report saved: {docx_filepath}")
        logger.info(f"   📊 {total} articles across {len(categories_data)} categories")
        return docx_filepath
