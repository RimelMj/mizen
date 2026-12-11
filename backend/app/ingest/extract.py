"""Day 3: extract and clean text from the PDFs in data/raw/.

Usage (from the repo root, with the virtualenv active):
    python backend/app/ingest/extract.py             # extract + summary table
    python backend/app/ingest/extract.py --preview   # also print a sample of each document

Output: data/extracted/<doc_id>.json, one file per PDF, with the cleaned text
of every page. PDF page numbers are used (not the JORT page numbers).
"""

import argparse
import collections
import html
import json
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

try:
    import pymupdf
except ImportError:  # older PyMuPDF versions expose the module as "fitz"
    import fitz as pymupdf

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "extracted"
HAS_PDFTOTEXT = shutil.which("pdftotext") is not None

# Reading order. The gazette pages have two columns and pdftotext's default mode sometimes
# mixes them up (Art. 4 before Art. 3 in the French investment law; the end of an article
# glued to the wrong article in the Arabic ones). Two fixes:
# - French: "-raw" returns the text in the order the PDF draws it, which is the right order.
# - Arabic: "-raw" returns the letters in visual order, so the default mode is kept (its
#   lines are correct) and the lines of each page are re-sorted by position instead:
#   right column first, since Arabic is read right to left (see extract_in_reading_order).
PDFTOTEXT_FLAGS = {"fr": ["-raw"]}

# Keep only the first N pages of these documents. The decree's remaining pages are
# the activity-code annex (tables of codes), which would only add noise to retrieval.
PAGE_LIMITS = {
    "decret_2017_390_fr": 4,
    "decret_2017_390_ar": 3,
}

# Whole lines matching one of these are page headers/footers, not content.
NOISE_PATTERNS = [
    # The running header has a dash right after the gazette name; requiring it keeps a
    # sentence that merely mentions the gazette ("ينشر بالرائد الرسمي ...").
    re.compile(r"Journal Officiel de la République Tunisienne\s*[—–-]"),
    re.compile(r"الرائد الرسمي للجمهورية التونسية\s*[—–-]"),
    re.compile(r"^\d{1,3}$"),  # lone page numbers
]

# Invisible bidirectional-text markers that Arabic PDFs embed around numbers.
# A closing marker right after a digit stands where a space was lost ("71لسنة"),
# so it becomes a space; every other marker is simply removed.
BIDI_AFTER_DIGIT = re.compile("(?<=[0-9])[\u202c\u2069]")
BIDI_OTHER = dict.fromkeys(
    map(ord, "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
)
# Glyph-only characters from the font (e.g. U+E825), not real text.
PRIVATE_USE = re.compile("[\ue000-\uf8ff]")
# Tatweel (ـ) stretches letters inside words ("قانـون") but a standalone one is the
# separator after an article number ("الفصل 4 ـ"), so only the first kind is removed.
INNER_TATWEEL = re.compile("(?<=[\u0621-\u064a])\u0640+(?=[\u0621-\u064a])")

# Rough count of article headings, only used as a sanity check in the summary.
ARTICLE_HEADING = {
    "fr": re.compile(
        r"^(?:Article premier|Article\s+\d+|Art\.\s*\d+)(?:\s*[-–—:]|\s+\d\)|\s+[IVX]+\s*-|\s*$)",
        re.MULTILINE,
    ),
    # "الفصل 4 ـ ...", "الفصل 67 :" or the 2017-8 style "الفصل :63" alone on a line
    "ar": re.compile(
        r"^الفصل\s+(?:\d+|الأول)\s*[ـ:]|^الفصل\s*:\s*\d+\s*$", re.MULTILINE
    ),
}


def clean_text(raw: str) -> str:
    """Normalize one page of extracted text and drop headers/footers."""
    # NFKC turns Arabic presentation forms (ﻷ, ﻹ, ﻻ ...) into normal letters
    text = unicodedata.normalize("NFKC", raw)
    text = BIDI_AFTER_DIGIT.sub(" ", text).translate(BIDI_OTHER)
    text = PRIVATE_USE.sub("", text)
    text = INNER_TATWEEL.sub("", text)

    lines = []
    for line in text.splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()
        if not line:
            continue
        if any(pattern.search(line) for pattern in NOISE_PATTERNS):
            continue
        lines.append(line)
    return "\n".join(lines)


def detect_language(doc_id: str) -> str:
    match = re.search(r"_(fr|ar|en)(?:_|$)", doc_id)
    return match.group(1) if match else "unknown"


def extract_with_pdftotext(path: Path, flags: list[str] = ()) -> list[str]:
    """Poppler's pdftotext keeps Arabic word order correct (PyMuPDF scrambles it)."""
    result = subprocess.run(
        ["pdftotext", *flags, "-enc", "UTF-8", str(path), "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    pages = result.stdout.split("\f")  # pdftotext separates pages with a form feed
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def letters_key(text: str) -> str:
    """The letters of a line, in alphabetical order: the same line gets the same key whether
    it comes from pdftotext's logical text or from the visual text of -bbox-layout."""
    text = unicodedata.normalize("NFKC", text).translate(BIDI_OTHER)
    return "".join(sorted(ch for ch in text if not ch.isspace()))


def layout_lines(path: Path) -> list[tuple[float, list[tuple]]]:
    """For each page: its width and, for every text line, (letters_key, (x0, y0, x1, y1))."""
    xml = subprocess.run(
        ["pdftotext", "-bbox-layout", "-enc", "UTF-8", str(path), "-"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    pages = []
    for page in re.finditer(r'<page width="([\d.]+)" height="[\d.]+">(.*?)</page>', xml, re.S):
        lines = []
        for line in re.finditer(
            r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>',
            page.group(2), re.S,
        ):
            words = [html.unescape(w) for w in re.findall(r"<word[^>]*>(.*?)</word>", line.group(5))]
            lines.append((letters_key("".join(words)), tuple(float(v) for v in line.groups()[:4])))
        pages.append((float(page.group(1)), lines))
    return pages


def reorder_lines(text: str, width: float, boxes: list[tuple], rtl: bool) -> str:
    """Re-sort the lines of one page by position. Each line of `text` is matched to its box
    by its letters, so no text is added, lost or changed, only moved. A line wider than 60%
    of the page (a title) splits the page into bands; inside a band one column is read
    before the other (the right one first when rtl), top to bottom."""
    boxes_by_key = collections.defaultdict(list)
    for key, box in boxes:
        boxes_by_key[key].append(box)

    placed, unplaced = [], []
    for line in text.splitlines():
        key = letters_key(line)
        if key and boxes_by_key.get(key):
            placed.append((line, boxes_by_key[key].pop(0)))
        elif line.strip():
            unplaced.append(line)  # no matching box: kept at the end of the page

    middle, ordered, band = width / 2, [], []

    def flush() -> None:
        right = sorted((i for i in band if (i[1][0] + i[1][2]) / 2 >= middle), key=lambda i: i[1][1])
        left = sorted((i for i in band if (i[1][0] + i[1][2]) / 2 < middle), key=lambda i: i[1][1])
        ordered.extend(right + left if rtl else left + right)
        band.clear()

    for item in sorted(placed, key=lambda i: i[1][1]):
        if item[1][2] - item[1][0] > 0.6 * width:
            flush()
            ordered.append(item)
        else:
            band.append(item)
    flush()
    return "\n".join([line for line, _ in ordered] + unplaced)


def extract_in_reading_order(path: Path, rtl: bool) -> list[str]:
    pages = extract_with_pdftotext(path)
    return [
        reorder_lines(text, width, boxes, rtl)
        for (width, boxes), text in zip(layout_lines(path), pages)
    ]


def extract_with_pymupdf(path: Path) -> list[str]:
    with pymupdf.open(path) as doc:
        return [page.get_text("text") for page in doc]


def extract_pdf(path: Path, language: str) -> list[dict]:
    if HAS_PDFTOTEXT:
        if language == "ar":
            raw_pages = extract_in_reading_order(path, rtl=True)
        else:
            raw_pages = extract_with_pdftotext(path, PDFTOTEXT_FLAGS.get(language, []))
    else:
        if language == "ar":
            print(f"  WARNING: {path.name} is Arabic and pdftotext is not installed; "
                  "PyMuPDF may scramble the word order. Install poppler.")
        raw_pages = extract_with_pymupdf(path)
    return [{"page": n, "text": clean_text(raw)} for n, raw in enumerate(raw_pages, start=1)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", action="store_true", help="print a text sample")
    args = parser.parse_args()

    pdf_paths = sorted(RAW_DIR.glob("*.pdf"))  # not recursive: put unused files in a subfolder
    if not pdf_paths:
        raise SystemExit(f"No PDF found in {RAW_DIR}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"{'document':32} {'lang':5} {'pages':>5} {'chars':>8} {'empty':>5} {'articles':>8}")

    for path in pdf_paths:
        doc_id = path.stem
        language = detect_language(doc_id)
        pages = extract_pdf(path, language)[: PAGE_LIMITS.get(doc_id)]

        record = {
            "doc_id": doc_id,
            "language": language,
            "source_file": path.name,
            "n_pages": len(pages),
            "pages": pages,
        }
        (OUT_DIR / f"{doc_id}.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        full_text = "\n".join(p["text"] for p in pages)
        empty_pages = sum(1 for p in pages if len(p["text"]) < 50)
        heading_re = ARTICLE_HEADING.get(language)
        n_articles = len(heading_re.findall(full_text)) if heading_re else "-"
        print(
            f"{doc_id:32} {language:5} {len(pages):>5} {len(full_text):>8} "
            f"{empty_pages:>5} {n_articles:>8}"
        )

        if args.preview:
            first = next((p for p in pages if p["text"]), None)
            if first:
                sample = "\n".join(first["text"].splitlines()[:8])
                print(f"--- {doc_id}, page {first['page']} ---\n{sample}\n")

    print(f"\nWrote {len(pdf_paths)} files to {OUT_DIR}")


if __name__ == "__main__":
    main()
