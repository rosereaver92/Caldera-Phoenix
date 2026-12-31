import re


def short_text(text):
    """Filter complete labelled lines. Never remove rival IDs or discarded choices."""
    rows = text.splitlines()
    boundary = [
        i for i, line in enumerate(rows) if line.startswith("End of the archive.")
    ]
    if len(boundary) != 1 or len(rows) < 2 or not rows[0].startswith("Independent "):
        raise ValueError("Unexpected synthetic paper")
    body = rows[1 : boundary[0]]
    ids = [m[1] for line in body if (m := re.match(r"^ACTIVE (K[1-7]) ", line))]
    if len(ids) != 7 or len(set(ids)) != 7:
        raise ValueError("Expected seven labelled records")
    kept = [line for line in body if re.match(r"^(?:ACTIVE |VOID |S\d{3} )", line)]
    if sum(row.startswith("ACTIVE ") and " VOID " in row for row in kept) != 7:
        raise ValueError("Missing alternate record")
    if any(
        re.search(r"\b(?:S\d{3}|K[1-7])\b", row) and row not in kept for row in body
    ):
        raise ValueError("Unlabelled reference")
    return "\n".join([rows[0], *kept, *rows[boundary[0] :]])
