# Module map

## Capabilities

| Capability | Public API | Verified target |
| --- | --- | --- |
| Whole-stream decode | `brotli_decompress`, `brotli_decompress_ints` | windows-x64 |
| Streaming decode with custom source/sink | `BrotliDecoder`, `BrotliSource`, `BrotliSink`, `MemSource`, `MemSink` | windows-x64 |
| File decode, sliding window | `brotli.files.brotli_file_decompress` | windows-x64 |
| File compression (greedy LZ77, about reference quality 1 to 3) | `brotli.encode_files.brotli_file_compress` | windows-x64 |
| Static dictionary and 121 transforms | internal (`brotli.dictdata`, `brotli.tables`) | windows-x64 |

Public import: `brotli`; install with `daomai install tigr_brotli-0.1.0`.

## Source ownership

- `__init__.tg`: decoder, ported from google/brotli c/dec (decode.c, huffman.c, state) with a ring buffer and sink instead of the C streaming state.
- `tables.tg`: context LUT and transform tables from c/common (context.c, transform.c).
- `dictdata.tg`: dictionary bytes from c/common dictionary data, base64 chunks.
- `files.tg`: file source and sink over `tigr_win32`.

## Dependencies

- `brotli.files` needs `tigr_win32`. The rest has none.

## Not covered

Large-window streams (above 24 bits), custom dictionaries.