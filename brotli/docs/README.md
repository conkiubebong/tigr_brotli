# brotli

Brotli decoder (RFC 7932) for Tigr, with the built-in static dictionary and transforms.

## Contents

- [API](#api)
- [Examples](#examples)
- [Limits](#limits)
- [Speed and memory](#speed-and-memory)
- [Tests](#tests)
- [Troubleshooting](#troubleshooting)

## API

| Function | What it does |
| --- | --- |
| `brotli_decompress(data: list[u8], max_output: int = 0) -> list[u8]` | decode a whole stream; `ValueError` on any corrupt, truncated or over-long input |
| `brotli_decompress_ints(data: list[int], max_output: int = 0) -> list[int]` | same with `list[int]` bytes, no u8 conversion copies |
| `files.brotli_file_decompress(src: str, dst: str, max_output: int = 0) -> int` | stream `src` to `dst` in 1 MiB chunks, return bytes written; `dst` is replaced |

`max_output` of 0 means unlimited; otherwise output beyond it raises `ValueError`. Classes `BrotliSource`, `BrotliSink`, `BrotliDecoder` allow custom input and output (`read_into(buf, off, n)`, `write_range(buf, start, n)`).

The file API never holds more than the stream window (at most 16 MiB, taken from the stream header) plus 1 MiB of input, so outputs over 1 GB are fine. The window ring is stored as `list[int]`, so a window-24 stream uses about 128 MB.

## Examples

```python
from brotli import brotli_decompress_ints

out = brotli_decompress_ints([0x3b])          # one empty stream: []
```

```python
from brotli.files import brotli_file_decompress

try:
    n = brotli_file_decompress("vendor.new.dat.br", "vendor.new.dat")
except ValueError as e:
    print("bad file:", e)
```

## Limits

- Large-window streams (window bits above 24) are rejected.
- Bytes after the final meta-block raise `ValueError`.
- Custom or shared dictionaries are not supported.
- `brotli.files` is Windows native only (uses `tigr_win32`); verified on windows-x64.
- Conversion between bytes and `list[int]` costs about 2 ns/byte on each side.

## Speed and memory

Native release build: vendor.new.dat.br 548 MB to 697 MB in 12.3 s (about 57 MB/s); prism 68 MB to 91 MB at 62 to 68 MB/s; copy-heavy data about 750 MB/s; literal-heavy about 8.6 ns/literal. The dictionary is decoded from base64 once per process (about 3 ms).

## Tests

`tests/test_brotli.tg` (vectors, every strict prefix rejected, junk and about 19000 mutation-fuzz runs), `tests/test_files.tg` (file API), `tests/differential.tg` (76 streams from the reference encoder, quality 0 to 11, windows 10 to 24, up to 20 MB, text using the dictionary; vectors made by `tests/reference/python/make_vectors.py`, not committed), `tests/bench.tg`. `make_transform_vector.py` builds a stream that uses all 121 transforms. Real `system`/`vendor`/`prism`/`optics` new.dat.br images were checked byte for byte against the reference decoder.

## Troubleshooting

- `brotli: ...` ValueError: the input is not a complete Brotli stream, or it carries trailing bytes. Android `.br` ROM files are a single stream.
- Slow under `daomai run`: use `daomai build --release`.
## Encoder

`brotli.encode_files`: `brotli_file_compress(src, dst)`; `brotli_file_compress_range(src, off, length, dst, first)` and `brotli_file_join(parts, dst)` let several processes compress one file in parts.
