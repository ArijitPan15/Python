# Single HTTP byte-range parser

A Python 3.9+ networking example for partial downloads. Given a Range header and a known representation length, return inclusive start and end offsets.

```python
from range_parser import parse_range
start, end = parse_range("bytes=-100", 1000)
# (900, 999)
```

A server honoring this range can return HTTP 206 with Content-Range: bytes 900-999/1000 and Content-Length: 100. This helper deliberately supports only one lowercase bytes range; it is not a complete HTTP implementation. Malformed or unsupported ranges may be ignored by a server; genuinely unsatisfiable ranges can produce 416. Do not map every ValueError to 416. Limit request header size at the HTTP layer.

Run from this directory: `python -m unittest -v`.
