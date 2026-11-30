"""Convert between a running-script Google Doc and the plain-text script markup.

  python3 -I script_docx.py to-markup <parsed.json> <out.txt>   # parse_script.py JSON -> markup
  python3 -I script_docx.py build <markup.txt> <out.docx>       # markup -> .docx for a Drive upload

The markup (see markup.md) keeps exactly what parse_script.py reads back: the two-column
K | T tables, the cue highlights, black (final) and red (slot / not written) text.
"""
import json
import re
import sys
import zipfile
from xml.sax.saxutils import escape

CUE = {"v": "00FF00", "m": "93C47D", "l": "FFFF00", "mu": "00FFFF", "c": "FF00FF", "sm": "FF9900"}
CUE_OF_BG = {"#" + v.lower(): k for k, v in CUE.items()} | {"#6aa84f": "m"}
SLOT, NOTE = "FF0000", "999999"
SLOT_OF_COLOR = {"#ff0000": "slot", "#9900ff": "slot"}


# --- markup -> docx ---------------------------------------------------------------

def runs_xml(text, bg=None, base_color="000000", italic=False):
    out = []
    for part in re.split(r"(⟦[^⟧]*⟧)", text):
        if not part:
            continue
        color = SLOT if part.startswith("⟦") else base_color
        rpr = ("<w:i/>" if italic else "") + f'<w:color w:val="{color}"/>'
        if bg:
            rpr += f'<w:shd w:val="clear" w:color="auto" w:fill="{bg}"/>'
        out.append(f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def para(line):
    for prefix, style in (("## ", "Heading2"), ("# ", "Heading1")):
        if line.startswith(prefix):
            return f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>{runs_xml(line[len(prefix):])}</w:p>'
    if line.startswith("//"):
        return f"<w:p>{runs_xml(line, base_color=NOTE, italic=True)}</w:p>"
    m = re.match(r"^\[([a-z,]+)\] (.*)$", line)
    if m and all(k in CUE for k in m.group(1).split(",")):
        return f"<w:p>{runs_xml(m.group(2), bg=CUE[m.group(1).split(',')[0]])}</w:p>"
    return f"<w:p>{runs_xml(line)}</w:p>"


def cell(lines, span=1):
    tcpr = f'<w:tcW w:w="{4800 * span}" w:type="dxa"/>' + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "")
    return f"<w:tc><w:tcPr>{tcpr}</w:tcPr>{''.join(para(l) for l in lines) or '<w:p/>'}</w:tc>"


def body_xml(src):
    body, rows, cur, mode = [], [], None, None

    def flush_row():
        nonlocal cur
        if cur is not None:
            rows.append(f"<w:tr>{cell(cur['K'], 2)}</w:tr>" if cur["kind"] == "FULL"
                        else f"<w:tr>{cell(cur['K'])}{cell(cur['T'])}</w:tr>")
        cur = None

    def flush_table():
        flush_row()
        if rows:
            borders = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="999999"/>'
                              for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
            body.append(f'<w:tbl><w:tblPr><w:tblW w:w="9600" w:type="dxa"/><w:tblBorders>{borders}</w:tblBorders></w:tblPr>'
                        f'<w:tblGrid><w:gridCol w:w="4800"/><w:gridCol w:w="4800"/></w:tblGrid>{"".join(rows)}</w:tbl><w:p/>')
            rows.clear()

    for line in (l.rstrip() for l in src.splitlines()):
        if line in ("=== FULL", "=== ROW"):
            flush_row()
            cur, mode = {"kind": line[4:], "K": [], "T": []}, "K"
        elif line in ("--- K", "--- T"):
            mode = line[4]
        elif line.startswith(("# ", "## ")):
            flush_table()
            body.append(para(line))
        elif line:
            (cur[mode] if cur is not None else body).append(line if cur is not None else para(line))
    flush_table()
    return "".join(body)


W = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
     'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
STYLES = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}>
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:sz w:val="20"/></w:rPr></w:rPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:pPr><w:spacing w:after="80"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="240" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="240" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style>
</w:styles>'''
CONTENT_TYPES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                 '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                 '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                 '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
DOC_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')


def build(markup_path, out_path):
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>'
           f'{body_xml(open(markup_path, encoding="utf-8").read())}'
           '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" '
           'w:header="0" w:footer="0" w:gutter="0"/></w:sectPr></w:body></w:document>')
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", STYLES)
        z.writestr("word/_rels/document.xml.rels", DOC_RELS)


# --- parse_script.py JSON -> markup -------------------------------------------------

def line_of(p):
    """One paragraph as markup lines. A paragraph with line breaks gives several lines."""
    cues = [CUE_OF_BG[r["bg"]] for r in p["runs"] if r.get("bg") in CUE_OF_BG]
    prefix = f"[{cues[0]}] " if cues else ""
    text = ""
    for r in p["runs"]:
        t = r["text"]
        if SLOT_OF_COLOR.get(r.get("color", "")) == "slot":
            t = f"⟦{t.strip()}⟧" if t.strip() and not t.strip().startswith("⟦") else t
        elif r.get("color") == "#" + NOTE.lower() and not text:
            t = t if t.lstrip().startswith("//") else "// " + t
        text += t
    text = text.replace("⟧⟦", "")
    return [prefix + l.strip() if i == 0 else l.strip() for i, l in enumerate(text.split("\n")) if l.strip()]


def to_markup(parsed_path, out_path):
    d = json.load(open(parsed_path, encoding="utf-8"))
    out, last_row, last_col = [], None, None
    for p in d["legend"] + d["paragraphs"]:  # legend = everything before the first table
        if not p["text"].strip():
            continue
        if p.get("table") is None:
            last_row = last_col = None
            out.extend(line_of(p))
            continue
        row = (p["table"], p["row"])
        if row != last_row:
            cols = {q["col"] for q in d["paragraphs"] if (q.get("table"), q.get("row")) == row and q["text"].strip()}
            out.append("=== ROW" if cols - {0} else "=== FULL")
            last_row, last_col = row, None
        if p["col"] != last_col and row_kind(out) == "ROW":
            out.append("--- K" if p["col"] == 0 else "--- T")
        last_col = p["col"]
        out.extend(line_of(p))
    open(out_path, "w", encoding="utf-8").write("\n".join(out) + "\n")


def row_kind(out):
    for line in reversed(out):
        if line.startswith("=== "):
            return line[4:]
    return None


if __name__ == "__main__":
    cmd, src, dst = sys.argv[1:4]
    {"build": build, "to-markup": to_markup}[cmd](src, dst)
