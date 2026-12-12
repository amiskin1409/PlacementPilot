"""Recover reading order and lost word gaps from uploaded PDFs."""
import re
from functools import lru_cache
from itertools import groupby
from io import BytesIO
from pathlib import Path

from pdfminer.high_level import extract_pages
from pdfminer.layout import LAParams, LTChar, LTContainer
from pdfminer.pdfexceptions import PDFException

from .catalog import SKILLS
from .evidence import _heading, has_portfolio_url, stack_like

SHORT_WORDS = {"a", "i", "an", "as", "at", "be", "by", "do", "go", "in", "is",
               "it", "my", "no", "of", "on", "or", "so", "to", "up", "us", "we"}


def _glyphs(box):
    for child in box:
        if isinstance(child, LTChar):
            yield child
        elif isinstance(child, LTContainer):
            yield from _glyphs(child)


@lru_cache(maxsize=1)
def _known_words() -> set[str]:
    """A small local dictionary plus every catalogued technology spelling.

    Used only as a last resort after coordinate extraction, and only for long
    runs that lost their spaces. Technology names are atomic so a repair never
    turns ``PostgreSQL`` into ``Postgre SQL``.
    """
    words: set[str] = set(SHORT_WORDS)
    path = Path(__file__).with_name("data") / "common_words.txt"
    try:
        words.update(word.casefold() for word in re.split(r"\s+", path.read_text(encoding="utf-8")))
    except OSError:
        pass
    for name, aliases in SKILLS.items():
        for value in [name, *aliases]:
            for part in re.split(r"[^a-z0-9]+", value.casefold()):
                if len(part) >= 3:
                    words.add(part)
    return words


def _segment_run(run: str) -> list[str] | None:
    """Split one jammed alphabetic run into dictionary words, if confident."""
    if not run.isalpha() or len(run) < 10:
        return None
    lower = run.casefold()
    words = _known_words()
    if lower in words:
        return None
    size = len(lower)
    cost = [10 ** 9] * (size + 1)
    back: list[int | None] = [None] * (size + 1)
    cost[0] = 0
    for start in range(size):
        if cost[start] == 10 ** 9:
            continue
        for end in range(start + 1, size + 1):
            piece = lower[start:end]
            if (len(piece) >= 3 or piece in SHORT_WORDS) and piece in words:
                # Prefer established longer words; short glue words stay cheap.
                candidate = cost[start] + 1 + (0.5 / len(piece) if len(piece) <= 2
                                               else 2.0 / len(piece))
                if candidate < cost[end]:
                    cost[end] = candidate
                    back[end] = start
    if cost[size] == 10 ** 9:
        return None
    pieces = []
    end = size
    while end:
        start = back[end]
        if start is None:
            return None
        pieces.append(run[start:end])
        end = start
    pieces.reverse()
    if len(pieces) < 2 or max(map(len, pieces)) < 4:
        return None
    return pieces


def repair_word_gaps(text: str) -> str:
    """Restore spaces inside long runs where a PDF lost its space glyphs.

    Coordinate gaps are handled first in :func:`reviewed_pdf_pages`. This
    dictionary pass only touches long alphabetic runs and leaves punctuation,
    digits, camel-case names and known technologies untouched.
    """
    def repair(match):
        token = match.group()
        if not token.isalpha() or token.casefold() in _known_words():
            return token
        pieces = _segment_run(token)
        return " ".join(pieces) if pieces else token

    text = re.sub(r"[A-Za-z]{10,}", repair, text)
    # A lost space glyph also removes the gap after list separators.
    return re.sub(r"([,;])(?=[A-Za-z])", r"\1 ", text)


def _page_rows(page) -> list[str]:
    """Rebuild visual rows from glyph coordinates, inserting lost gaps."""
    glyphs = [glyph for glyph in _glyphs(page) if glyph.get_text().strip()]
    if not glyphs:
        return []
    glyphs.sort(key=lambda glyph: (-round(glyph.y0, 1), glyph.x0))
    rows: list[dict] = []
    for glyph in glyphs:
        tolerance = max(0.8, glyph.size * 0.4)
        for row in reversed(rows[-3:]):
            if abs(row["y0"] - glyph.y0) <= tolerance:
                row["glyphs"].append(glyph)
                break
        else:
            rows.append({"y0": glyph.y0, "glyphs": [glyph]})
    rows.sort(key=lambda row: -row["y0"])
    lines = []
    for row in rows:
        row["glyphs"].sort(key=lambda glyph: glyph.x0)
        text = ""
        previous = None
        for glyph in row["glyphs"]:
            if previous is not None:
                gap = glyph.x0 - previous.x1
                size = max(glyph.size, previous.size) or glyph.height
                if (gap > size * 0.18 and previous.get_text().isalnum()
                        and glyph.get_text().isalnum()):
                    text += "    " if gap > size * 2.5 else " "
            text += glyph.get_text()
            previous = glyph
        lines.append(text)
    return lines


def _looks_jammed(text: str) -> bool:
    return bool(re.search(r"[A-Za-z]{18,}", text)) or (
        len(text) > 120 and text.count(" ") < len(text) * 0.04
    )


def reviewed_pdf_pages(data, originals, column_pages):
    """Reconstruct visual rows using glyph gaps and baselines for single-column pages."""
    result = list(originals)
    try:
        for index, page in enumerate(extract_pages(BytesIO(data), laparams=LAParams(word_margin=0.08))):
            if index >= len(originals) or index + 1 in column_pages or not originals[index].strip():
                continue
            original = originals[index]
            lines = _page_rows(page)
            text = "\n".join(repair_word_gaps(line) for line in lines)
            links = [line for line in original.splitlines() if line.startswith(("https://", "http://"))
                     and line not in text]
            compact_original = len("".join(original.split())) - sum(len(link) for link in links)
            compact_text = len("".join(text.split()))
            usable = (text.strip() and "(cid:" not in text
                      and compact_text >= .8 * max(compact_original, 1))
            if usable and (_looks_jammed(original) or text.count(" ") >= original.count(" ")):
                result[index] = "\n".join([*links, text])
            elif _looks_jammed(original):
                # Coordinates were unavailable but the run still lost its gaps.
                result[index] = "\n".join([*links, repair_word_gaps(original)])
    except (PDFException, ValueError, IndexError, KeyError):
        pass  # Keep the established extractor's text for unsupported PDFs.
    return result


def restore_fragment_spacing(raw, fragments):
    """Use separate PDF text runs to recover lost gaps on a shared baseline."""
    replacements = {}
    for _, group in groupby(fragments, key=lambda item: round(item[1], 1)):
        parts = [text for _, _, text in group]
        if len(parts) < 2 or any("\n" in part for part in parts):
            continue
        separator = "    " if len(parts) == 2 and stack_like(parts[1]) else " "
        replacements["".join("".join(parts).split())] = separator.join(parts)
    return "\n".join(replacements.get("".join(line.split()), line) for line in raw.splitlines())


def page_text(page, column_pages=None):
    raw = ordered_text(page, column_pages)
    if not raw.strip():
        return raw
    links = []
    annotations = page.get("/Annots")
    for annotation in annotations.get_object() if annotations else []:
        action = annotation.get_object().get("/A")
        if not action:
            continue
        action = action.get_object()
        url = str(action.get("/URI") or "").strip()
        if (action.get("/S") == "/URI" and url.startswith(("https://", "http://"))
                and has_portfolio_url(url) and url not in raw and url not in links):
            links.append(url)
    return "\n".join([*links, raw])


def ordered_text(page, column_pages=None):
    fragments = []

    def collect(text, cm, tm, font, size):
        if text.strip():
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            fragments.append((x, y, text.strip()))

    raw = page.extract_text(visitor_text=collect) or ""
    raw = restore_fragment_spacing(raw, fragments)
    if page.rotation or len(fragments) < 4:
        return raw

    headings = [(x, y) for x, y, text in fragments
                if len(text) <= 120 and "\n" not in text and _heading(text)]
    starts = sorted({x for x, _ in headings})
    if len(starts) < 2:
        return raw
    left_edge, right_edge = max(zip(starts, starts[1:]), key=lambda pair: pair[1] - pair[0])
    if right_edge - left_edge < float(page.cropbox.width) * 0.22:
        return raw

    # Lines above the first section may be a full-width name or contact header.
    top = max(y for _, y in headings)
    header = [item for item in fragments if item[1] > top + 2]
    body = [item for item in fragments if item[1] <= top + 2]
    split = right_edge - 8  # Allow a small negative indent for bullets under a heading.
    left = [item for item in body if item[0] < split]
    right = [item for item in body if item[0] >= split]
    if min(len(left), len(right)) < 2:
        return raw
    # Separate vertical sections can have different margins without forming columns.
    overlap_top = min(max(y for _, y, _ in col) for col in (left, right))
    overlap_bottom = max(min(y for _, y, _ in col) for col in (left, right))
    if overlap_top < overlap_bottom:
        return raw
    if column_pages is not None:
        column_pages.append(page.page_number + 1)
    return "\n".join(text for column in (header, left, right)
                     for _, _, text in sorted(column, key=lambda item: -item[1]))
