import re


def table_chunks(title, markdown):
    """One extra chunk per Markdown table: its rows one per line, headed by the
    document title and the nearest section heading.

    Plain-text export puts every table cell on its own line, so a row's cells
    lose each other and a chunk mixes fragments of several rows (eval q15).
    These chunks are added alongside the normal ones, which stay unchanged.
    """
    chunks = []
    heading, rows = "", None
    for line in markdown.splitlines() + [""]:
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [_clean_markdown(c) for c in s[1:-1].split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):  # skip the |---| row
                rows = (rows or []) + [" | ".join(cells)]
            continue
        if rows:
            chunks.append(f"{title} - {heading}\n" + "\n".join(rows))
        rows = None
        if s.startswith("#"):
            heading = _clean_markdown(s.lstrip("#"))
    return chunks


def _clean_markdown(s):
    """Drops Markdown escapes and bold/italic markers, so chunk text matches the plain export."""
    s = re.sub(r"\\(.)", r"\1", s).replace("**", "")
    return re.sub(r"(?<!\w)\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"\1", s).strip()


def chunk_text(text, chunk_size=1000, chunk_overlap=150):
    """Recursive character chunking: splits on paragraph, then line, then
    sentence, then word boundaries, so chunks stay semantically coherent
    instead of being cut mid-sentence. Adjacent chunks overlap so context
    isn't lost at the boundary.
    """
    separators = ["\n\n", "\n", ". ", " "]
    chunks = _split(text, separators, chunk_size)
    return _add_overlap(chunks, chunk_overlap)


def _split(text, separators, chunk_size):
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    separator = separators[0] if separators else ""
    remaining_separators = separators[1:]
    parts = text.split(separator) if separator else list(text)

    chunks = []
    current = ""

    for part in parts:
        candidate = current + (separator if current else "") + part
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current.strip())
            if len(part) > chunk_size and remaining_separators:
                chunks.extend(_split(part, remaining_separators, chunk_size))
                current = ""
            else:
                current = part

    if current.strip():
        chunks.append(current.strip())

    return chunks


def _add_overlap(chunks, chunk_overlap):
    if not chunks:
        return chunks

    overlapped = [chunks[0]]
    for i in range(1, len(chunks)):
        prev_tail = chunks[i - 1][-chunk_overlap:]
        overlapped.append((prev_tail + " " + chunks[i]).strip())

    return overlapped
