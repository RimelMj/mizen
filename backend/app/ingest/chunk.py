"""Day 4: split the extracted documents into one chunk per article.

Usage (from the repo root, with the virtualenv active):
    python backend/app/ingest/chunk.py                  # build data/chunks.jsonl + stats
    python backend/app/ingest/chunk.py --preview        # also print a sample of each document
    python backend/app/ingest/chunk.py --show loi_2016_71_fr:art12   # print one chunk

Input : data/extracted/<doc_id>.json   (written by extract.py)
Output: data/chunks.jsonl              (one JSON object per line, one line per chunk)

Each chunk keeps its metadata (document, article, section, pages) and two texts:
  text        the article body, for display and citation
  embed_text  "<reference> (<section>):" + body, the text that gets embedded on Day 5
"""

import argparse
import json
import re
import statistics
from pathlib import Path

from extract import ARTICLE_HEADING  # same folder: reuse the heading regexes

ROOT = Path(__file__).resolve().parents[3]
IN_DIR = ROOT / "data" / "extracted"
OUT_FILE = ROOT / "data" / "chunks.jsonl"

# An article longer than this is split at paragraph boundaries (about 450 tokens).
MAX_CHARS = 1800

# How each document is cited. "n_articles" is the number of articles the law itself
# contains; it is only used to check that the parser found them all.
DOCS = {
    "loi_2016_71": {
        "fr": "Loi n° 2016-71 du 30 septembre 2016 (loi de l'investissement)",
        "ar": "القانون عدد 71 لسنة 2016 المؤرخ في 30 سبتمبر 2016 (قانون الاستثمار)",
        "n_articles": 36,
    },
    "loi_2017_8": {
        "fr": "Loi n° 2017-8 du 14 février 2017 (refonte du dispositif des avantages fiscaux)",
        "ar": "القانون عدد 8 لسنة 2017 المؤرخ في 14 فيفري 2017 (مراجعة منظومة الامتيازات الجبائية)",
        "n_articles": 23,
        # Article 1 of this law inserts articles 63 to 77 into this code:
        "nested_in": {
            "fr": "code de l'IRPP et de l'IS",
            "ar": "مجلة الضريبة على دخل الأشخاص الطبيعيين والضريبة على الشركات",
        },
    },
    "decret_2017_390": {
        "fr": "Décret gouvernemental n° 2017-390 du 9 mars 2017",
        "ar": "الأمر الحكومي عدد 390 لسنة 2017 المؤرخ في 9 مارس 2017",
        "n_articles": 14,
    },
}
# Documents that are not legal texts are not chunked by article.
SKIP = {"guide_ote_ch1_fr": "guide, not a law: no articles (add it later with its own chunker)"}

# ---------------------------------------------------------------- noise and structure

# Page footers and running titles that survive extract.py.
FOOTER = re.compile(r"^(?:Page \d+|N° \d+|عدد \d+|صفحة \d+|lois|décrets?|القوانين|الأوامر|_+)$", re.I)

# The "(1) Travaux préparatoires" footnote at the bottom of the first page. It starts at
# this line (in Arabic a dash precedes it and the parenthesis is unbalanced) and ends at
# the first line that finishes with a full stop (French) or with the year (Arabic).
FOOTNOTE_START = re.compile(r"^[ـ_\s]*\(\s*\d+\)?\s*(?:Travaux préparatoires|الأعمال التحضيرية)")
FOOTNOTE_END = re.compile(r"(?:\.|\d{4})$")

# End of the text: the closing formula and the signatures are not part of any article.
CLOSING = {
    "fr": re.compile(r"^(?:La présente loi sera publiée|Tunis, le)"),
    "ar": re.compile(r"^(?:ينشر هذا القانون|كقانون من قوانين الدولة|تونس في)"),
}

_ORD = r"(?:الأول|الثاني|الثالث|الرابع|الخامس|السادس|السابع|الثامن|التاسع|العاشر)"
# Section titles, with their depth: 1 = title, 2 = chapter, 3 = section, 4 = sub-section.
# They sit just before the next article's heading, so they would end up glued to the
# end of the previous article unless they are cut off and kept as metadata instead.
STRUCT = {
    "fr": [
        (1, re.compile(r"^(?:TITRE|Titre)\s+(?:PREMIER|premier|[IVX]+)\s*$")),
        (2, re.compile(r"^(?:CHAPITRE|Chapitre)\s+(?:PREMIER|premier|[IVX]+|\d+)\s*$")),
        (4, re.compile(r"^Sous-section\s+(?:[IVX]+|\d+)(?:\s*[-–—]|\s*$)")),
        (3, re.compile(r"^Section\s+(?:[IVX]+|\d+)(?:\s*[-–—]|\s*$)")),
    ],
    "ar": [
        (1, re.compile(rf"^العنوان\s+{_ORD}\s*$")),
        (2, re.compile(rf"^الباب\s+{_ORD}\s*$")),
        (4, re.compile(rf"^القسم الفرعي\s+{_ORD}\s*$")),
        (3, re.compile(rf"^القسم\s+{_ORD}\s*$")),
    ],
}

# "Article 12 -", "Art. 3 1)", "الفصل 4 ـ", "الفصل :63" ... : the marker is removed from
# the body because the reference already says which article it is.
HEADING_NUMBER = {
    "fr": re.compile(r"(?:Article|Art\.)\s*(premier|\d+)"),
    "ar": re.compile(r"الفصل\s*:?\s*(الأول|\d+)"),
}
HEADING_MARKER = {
    "fr": re.compile(r"^(?:Article|Art\.)\s*(?:premier|\d+)\s*(?:[-–—:]\s*)?"),
    "ar": re.compile(r"^الفصل\s*:?\s*(?:الأول|\d+)\s*[ـ:]?\s*"),
}

# A line starting like this opens a new paragraph: "1)", "a)", "II-", "- ...", "ـ ...".
LIST_MARKER = re.compile(r"^(?:\d+\s*[)\-–.ـ]\s|[a-zA-Zأ-ي]\s*[)ـ]\s|[IVX]+\s*[-–ـ.]|[-–•ـ]\s)")


# ---------------------------------------------------------------- helpers

def heading_number(line: str, language: str) -> int:
    word = HEADING_NUMBER[language].match(line).group(1)
    return 1 if word in ("premier", "الأول") else int(word)


def article_label(number: int, language: str) -> str:
    if language == "fr":
        return "Article premier" if number == 1 else f"Article {number}"
    return "الفصل الأول" if number == 1 else f"الفصل {number}"


def struct_level(line: str, language: str):
    for level, pattern in STRUCT[language]:
        if pattern.match(line):
            return level
    return None


def cut_structure(lines: list, language: str, start: int = 0):
    """Split off the section titles at the end of a segment.

    Returns (body_lines, struct_entries): struct_entries is a list of (level, title),
    where the title is the heading line plus the lines that wrap after it.
    """
    for i in range(start, len(lines)):
        if struct_level(lines[i][1], language):
            body, tail = lines[:i], lines[i:]
            break
    else:
        return lines, []
    entries = []
    for _, text in tail:
        level = struct_level(text, language)
        if level:
            entries.append([level, text])
        else:
            entries[-1][1] += " " + text
    return body, [(level, title) for level, title in entries]


def update_stack(stack: list, entries: list) -> None:
    for level, title in entries:
        stack[:] = [e for e in stack if e[0] < level]
        stack.append((level, title))


def to_paragraphs(lines: list) -> list:
    """Join the wrapped PDF lines into paragraphs (a list marker starts a new one)."""
    paragraphs = []
    for text in lines:
        if paragraphs and not LIST_MARKER.match(text):
            # "2011-" at the end of a line + "89" on the next one is the number 2011-89
            glue = "" if paragraphs[-1].endswith("-") and not paragraphs[-1].endswith(" -") else " "
            paragraphs[-1] += glue + text
        else:
            paragraphs.append(text)
    return paragraphs


def split_long(paragraph: str, max_chars: int) -> list:
    """Split one oversized paragraph at sentence ends, then at spaces as a last resort."""
    pieces, current = [], ""
    for sentence in re.split(r"(?<=[.;؛])\s+", paragraph):
        while len(sentence) > max_chars:
            cut = sentence.rfind(" ", 0, max_chars) or max_chars
            pieces.append(sentence[:cut])
            sentence = sentence[cut:].strip()
        if current and len(current) + len(sentence) + 1 > max_chars:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        pieces.append(current)
    return pieces


def pack(paragraphs: list, max_chars: int) -> list:
    """Group paragraphs into parts of at most max_chars, never cutting a paragraph
    unless it is longer than max_chars by itself."""
    parts, current = [], ""
    for paragraph in paragraphs:
        for piece in split_long(paragraph, max_chars) if len(paragraph) > max_chars else [paragraph]:
            if current and len(current) + len(piece) + 1 > max_chars:
                parts.append(current)
                current = piece
            else:
                current = f"{current}\n{piece}".strip()
    if current:
        parts.append(current)
    return parts


# ---------------------------------------------------------------- main logic

def chunk_document(record: dict, max_chars: int) -> list:
    doc_id, language = record["doc_id"], record["language"]
    base = re.sub(r"_(fr|ar)$", "", doc_id)
    meta = DOCS[base]
    doc_ref = meta[language]
    nested_in = meta.get("nested_in", {}).get(language)
    heading = ARTICLE_HEADING[language]

    lines, in_footnote = [], False
    for page in record["pages"]:
        for text in page["text"].splitlines():
            if FOOTER.match(text):
                continue
            if FOOTNOTE_START.match(text):
                in_footnote = True
            if in_footnote:
                in_footnote = not FOOTNOTE_END.search(text)
                continue
            lines.append((page["page"], text))
    starts = [i for i, (_, text) in enumerate(lines) if heading.match(text)]
    if not starts:
        return []

    # Everything before the first article (title, visas) is not an article.
    _, pending = cut_structure(lines[: starts[0]], language)
    stack, chunks = [], []
    last_top, top, was_nested = 0, 0, False

    for k, start in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        segment = lines[start:end]
        number = heading_number(segment[0][1], language)

        # The law has articles 1..n_articles. A higher number (63 inside article 1 of law
        # 2017-8) is an article of another code, quoted inside the current article.
        nested = number > meta["n_articles"]
        if not nested:
            if number != last_top + 1:
                print(f"  WARNING {doc_id}: article {number} comes after article {last_top}")
            last_top = top = number
            if was_nested:
                stack.clear()  # the nested code's sections do not apply to the law's own articles
        was_nested = nested
        # In the Arabic text a sub-section title may come right after the article heading
        # (heading, title line, body) instead of before it: it belongs to this article.
        leading = []
        if len(segment) > 2 and struct_level(segment[1][1], language):
            leading = [(struct_level(segment[1][1], language), f"{segment[1][1]} {segment[2][1]}")]
            segment = segment[:1] + segment[3:]
        update_stack(stack, pending + leading)
        section = " > ".join(title for _, title in stack)

        if k + 1 < len(starts):
            segment, struct = cut_structure(segment, language, start=1)
            pending = struct
        else:  # last article: drop the closing formula and the signatures
            for i, (_, text) in enumerate(segment):
                if CLOSING[language].match(text):
                    segment = segment[:i]
                    break
            pending = []

        body_lines = [text for _, text in segment]
        body_lines[0] = HEADING_MARKER[language].sub("", body_lines[0])
        body_lines = [text for text in body_lines if text]
        parts = pack(to_paragraphs(body_lines), max_chars)
        if not parts:
            print(f"  WARNING {doc_id}: article {number} is empty")
            continue

        label = article_label(top, language)
        if nested:
            if language == "fr":
                label += f", article {number} du {nested_in}"
            else:
                label += f"، الفصل {number} من {nested_in}"
        reference = f"{doc_ref}, {label}"
        page_start, page_end = segment[0][0], segment[-1][0]
        article_id = f"art{top}" + (f"-n{number}" if nested else "")

        for p, body in enumerate(parts, start=1):
            suffix = ""
            if len(parts) > 1:
                suffix = f" (partie {p}/{len(parts)})" if language == "fr" else f" (الجزء {p}/{len(parts)})"
            header = reference + suffix + (f" ({section})" if section else "")
            chunks.append({
                "id": f"{doc_id}:{article_id}" + (f":p{p}" if len(parts) > 1 else ""),
                "doc_id": doc_id,
                "language": language,
                "doc_ref": doc_ref,
                "article": number,
                "parent_article": top if nested else None,
                "reference": reference,
                "section": section,
                "page_start": page_start,
                "page_end": page_end,
                "part": p,
                "n_parts": len(parts),
                "text": body,
                "embed_text": f"{header}:\n{body}",
                "n_chars": len(body),
            })
    return chunks


def check(doc_id: str, chunks: list) -> list:
    """Compare what was found with what the law contains."""
    problems = []
    expected = DOCS[re.sub(r"_(fr|ar)$", "", doc_id)]["n_articles"]
    top = sorted({c["article"] for c in chunks if c["parent_article"] is None})
    if top != list(range(1, expected + 1)):
        missing = sorted(set(range(1, expected + 1)) - set(top))
        problems.append(f"expected articles 1..{expected}, found {len(top)} (missing: {missing})")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--max-chars", type=int, default=MAX_CHARS, help="split articles longer than this")
    parser.add_argument("--preview", action="store_true", help="print a sample of each document")
    parser.add_argument("--show", metavar="CHUNK_ID", help="print one chunk of the existing chunks.jsonl")
    args = parser.parse_args()

    if args.show:
        found = [
            chunk
            for chunk in map(json.loads, OUT_FILE.read_text(encoding="utf-8").splitlines())
            if chunk["id"] == args.show or chunk["id"].startswith(args.show + ":p")  # all parts
        ]
        if not found:
            raise SystemExit(f"No chunk with id {args.show!r} in {OUT_FILE}")
        for chunk in found:
            print(f"[{chunk['id']}]\n{chunk['embed_text']}\n")
        return

    paths = sorted(IN_DIR.glob("*.json"))
    if not paths:
        raise SystemExit(f"No JSON found in {IN_DIR}: run extract.py first")

    all_chunks = []
    print(f"{'document':20} {'chunks':>6} {'articles':>8} {'nested':>6} {'split':>5} {'min':>5} {'median':>6} {'max':>5}")
    for path in paths:
        record = json.loads(path.read_text(encoding="utf-8"))
        doc_id = record["doc_id"]
        if doc_id in SKIP:
            print(f"{doc_id:20} skipped: {SKIP[doc_id]}")
            continue
        chunks = chunk_document(record, args.max_chars)
        all_chunks += chunks

        sizes = [c["n_chars"] for c in chunks]
        own = {c["article"] for c in chunks if c["parent_article"] is None}
        nested = {c["article"] for c in chunks if c["parent_article"] is not None}
        split = sum(1 for c in chunks if c["n_parts"] > 1 and c["part"] == 1)
        print(f"{doc_id:20} {len(chunks):>6} {len(own):>8} {len(nested):>6} {split:>5} "
              f"{min(sizes):>5} {int(statistics.median(sizes)):>6} {max(sizes):>5}")
        for problem in check(doc_id, chunks):
            print(f"  WARNING {doc_id}: {problem}")

        if args.preview:
            for chunk in chunks[:2]:
                print(f"--- {chunk['id']} (pages {chunk['page_start']}-{chunk['page_end']})")
                print(chunk["embed_text"][:400])
            print()

    OUT_FILE.write_text(
        "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in all_chunks), encoding="utf-8"
    )
    print(f"\nWrote {len(all_chunks)} chunks to {OUT_FILE}")


if __name__ == "__main__":
    main()