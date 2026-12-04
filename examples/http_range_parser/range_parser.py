"""Parse a single HTTP byte range for a known representation size."""
import re

def parse_range(header: str, size: int) -> tuple[int, int]:
    """Return inclusive bounds; raise ValueError for unsupported ranges."""
    if size <= 0:
        raise ValueError("empty representation")
    match = re.fullmatch(r"bytes=([0-9]*)-([0-9]*)", header)
    if not match:
        raise ValueError("unsupported range")
    first, last = match.groups()
    if not first:
        if not last or int(last) == 0:
            raise ValueError("invalid suffix")
        return max(0, size - int(last)), size - 1
    start = int(first)
    end = min(int(last), size - 1) if last else size - 1
    if start >= size or end < start:
        raise ValueError("unsatisfiable range")
    return start, end
