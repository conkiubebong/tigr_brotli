# tigr_brotli

Pure-Tigr Brotli (RFC 7932) decoder with the 122,784-byte static dictionary and all 121 transforms. Made for Android `*.new.dat.br` ROM files.

## Install

```sh
daomai install tigr_brotli-0.1.0
```

## Quick start

```python
from brotli import brotli_decompress
from brotli.files import brotli_file_decompress

raw = brotli_decompress(data)                                  # list[u8] -> list[u8], ValueError if corrupt
written = brotli_file_decompress("system.new.dat.br", "system.new.dat")   # streams to disk, returns bytes written
```

`brotli.files` needs `tigr_win32` and a native build (`daomai build ... --release`); `import brotli` alone is pure and also runs under `daomai run`.

Speed (native release, Windows x64): about 57 MB/s of output on a 548 MB to 697 MB vendor image. Details, limits and tests: [brotli/docs/README.md](brotli/docs/README.md).

## Origin

Decoder logic ported from google/brotli (MIT, https://github.com/google/brotli v1.2.1, c/dec and c/common) including its static dictionary and transforms. The upstream license text is in `brotli/LICENSE-UPSTREAM`.