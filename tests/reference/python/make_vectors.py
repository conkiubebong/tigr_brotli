"""Make Brotli test vectors for tigr_brotli: NAME.br (compressed) and NAME.raw (original) pairs.

Needs the reference encoder:  pip install brotli
Run:  python make_vectors.py OUTDIR [DICTIONARY_FILE]
DICTIONARY_FILE is optional: a copy of the 122,784-byte static dictionary (dictionary.bin)
makes the text vectors use many dictionary words and transforms.
"""
import os
import random
import struct
import sys

import brotli


def words_text(rnd, words, n):
    """Text made of dictionary words with the case and punctuation the transforms cover."""
    out = bytearray()
    while len(out) < n:
        w = rnd.choice(words)
        k = rnd.random()
        if k < 0.15:
            w = w[:1].upper() + w[1:]
        elif k < 0.2:
            w = w.upper()
        sep = rnd.choice([b" ", b" ", b" ", b", ", b". ", b"\n", b" the ", b"/", b"=\"", b"\">"])
        out += w + sep
    return bytes(out[:n])


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rnd = random.Random(20261222)
    vectors = []

    def add(name, data, **kw):
        vectors.append((name, data, kw))

    # tiny inputs at several qualities
    for q in (0, 1, 5, 9, 11):
        for n in (0, 1, 2, 3, 10, 100):
            add("tiny_q%d_%d" % (q, n), bytes(rnd.randrange(256) for _ in range(n)), quality=q)
    # text from the static dictionary
    words = [b"time", b"people", b"the", b"download", b"information", b"because", b"between", b"government"]
    if len(sys.argv) > 2:
        d = open(sys.argv[2], "rb").read()
        off = 0
        words = []
        for length in range(4, 25):
            bits = [0, 0, 0, 0, 10, 10, 11, 11, 10, 10, 10, 10, 10, 9, 9, 8, 7, 7, 8, 7, 7, 6, 6, 5, 5][length]
            for i in range(1 << bits):
                words.append(d[off + i * length: off + (i + 1) * length])
            off += length << bits
        words = [w for w in words if w.isalpha()]
    for q in (5, 9, 11):
        add("dict_text_q%d" % q, words_text(rnd, words, 300000), quality=q, lgwin=22)
    add("dict_text_q11_small", words_text(rnd, words, 3000), quality=11, lgwin=16)
    add("dict_text_font_mode", words_text(rnd, words, 50000), quality=11, mode=brotli.MODE_FONT)
    add("dict_text_text_mode", words_text(rnd, words, 50000), quality=11, mode=brotli.MODE_TEXT)
    # window sizes against data larger than the window (ring wraps many times)
    big = words_text(rnd, words, 3000000)
    for w in (10, 11, 12, 16, 18, 20, 22, 24):
        add("window_%d" % w, big[:1500000], quality=5, lgwin=w)
    # more than one 16 MiB window of data
    add("over_16mib_lgwin24", words_text(rnd, words, 20000000), quality=4, lgwin=24)
    # qualities and block sizes
    sample = words_text(rnd, words, 700000)
    for q in range(0, 12):
        add("quality_%d" % q, sample, quality=q, lgwin=22)
    for lb in (16, 18, 20, 24):
        add("lgblock_%d" % lb, sample, quality=9, lgwin=22, lgblock=lb)
    # source code / markup and binary
    for root in (r"E:\github\Tigr\docs", r"E:\github\tigr_zstd"):
        buf = bytearray()
        for dp, dn, fn in os.walk(root):
            for f in sorted(fn):
                if f.endswith((".md", ".tg", ".json")):
                    try:
                        buf += open(os.path.join(dp, f), "rb").read()
                    except OSError:
                        pass
                if len(buf) > 3000000:
                    break
        if buf:
            add("source_%s" % os.path.basename(root), bytes(buf), quality=11, lgwin=22)
    exe = sys.executable
    if os.path.exists(exe):
        add("binary_exe", open(exe, "rb").read(), quality=9, lgwin=22)
    # incompressible data: uncompressed meta-blocks
    add("random_1mb", bytes(rnd.randrange(256) for _ in range(1 << 20)), quality=5)
    add("random_100k_q0", bytes(rnd.randrange(256) for _ in range(100000)), quality=0)
    # long and periodic runs
    add("zeros_20mb", bytes(20000000), quality=5, lgwin=24)
    add("period_1", b"a" * 1000000, quality=5)
    add("period_2", b"ab" * 500000, quality=5)
    add("period_3", b"abc" * 300000, quality=5)
    add("period_7", b"abcdefg" * 100000, quality=9)
    add("lorem_mixed", (b"The quick brown fox jumps over the lazy dog. " * 40 + bytes(range(256))) * 200, quality=11)
    # structured numbers (distance parameters with postfix / direct codes)
    add("int32_table", b"".join(struct.pack("<I", 1000000 + i * 7 + (i % 5)) for i in range(200000)), quality=11, lgwin=22)
    add("int16_table", b"".join(struct.pack("<H", (i * 13) & 0xFFFF) for i in range(300000)), quality=11, lgwin=22)

    for name, data, kw in vectors:
        comp = brotli.compress(data, **kw)
        open(os.path.join(out, name + ".raw"), "wb").write(data)
        open(os.path.join(out, name + ".br"), "wb").write(comp)

    # streaming encoder: several meta-blocks, flushes (empty metadata blocks) and a finish
    for name, data in (("stream_flush", words_text(rnd, words, 400000)), ("stream_binary", bytes(rnd.randrange(256) for _ in range(300000)))):
        c = brotli.Compressor(quality=6, lgwin=18)
        parts = []
        for i in range(0, len(data), 50000):
            parts.append(c.process(data[i:i + 50000]))
            parts.append(c.flush())
        parts.append(c.finish())
        open(os.path.join(out, name + ".raw"), "wb").write(data)
        open(os.path.join(out, name + ".br"), "wb").write(b"".join(parts))
    print("wrote", len(vectors) + 2, "pairs to", out)


main()