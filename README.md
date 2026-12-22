# tigr_brotli

Brotli (RFC 7932) decoder for Tigr with the built-in static dictionary: one-shot and streaming file decompression for Android new.dat.br ROM files.

## Install

```sh
daomai install tigr_brotli
```

## Import

```python
import brotli
```

## Origin

Decoder logic ported from google/brotli (MIT, https://github.com/google/brotli v1.2.1, c/dec and c/common) including its static dictionary and transforms.

The upstream license text is in `LICENSE-UPSTREAM`. Keep it and its copyright notice in every release.
