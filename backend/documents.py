"""Recover reading order on pages with two independently headed text columns."""
from itertools import groupby
from .evidence import _heading, has_portfolio_url, stack_like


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
