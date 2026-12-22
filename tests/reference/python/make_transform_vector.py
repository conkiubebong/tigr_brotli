"""Make a Brotli stream that uses every one of the 121 dictionary transforms.

Writes transforms.br and transforms.raw (the output of the reference decoder) to OUTDIR.
Needs:  pip install brotli
Run:    python make_transform_vector.py OUTDIR DICTIONARY_FILE
The stream is built by hand: one meta-block of copy commands that all point into the static
dictionary, with fixed-length prefix codes.
"""
import os
import random
import sys

import brotli

SIZE_BITS = [0, 0, 0, 0, 10, 10, 11, 11, 10, 10, 10, 10, 10, 9, 9, 8, 7, 7, 8, 7, 7, 6, 6, 5, 5]
CPY_OFF = [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 18, 22, 30, 38, 54, 70, 102, 134, 198, 326, 582, 1094, 2118]
CPY_BITS = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 7, 8, 9, 10, 24]
CL_ORDER = [1, 2, 3, 4, 0, 5, 17, 6, 16, 7, 8, 9, 10, 11, 12, 13, 14, 15]
CL_PLEN = [2, 2, 2, 3, 2, 2, 2, 4, 2, 2, 2, 3, 2, 2, 2, 4]
CL_PVAL = [0, 4, 3, 2, 0, 4, 3, 1, 0, 4, 3, 2, 0, 4, 3, 5]


class Bits:
    def __init__(self):
        self.acc = 0
        self.n = 0

    def put(self, value, count):
        for i in range(count):
            self.acc |= ((value >> i) & 1) << self.n
            self.n += 1

    def put_code(self, code, length):
        for i in range(length - 1, -1, -1):
            self.acc |= ((code >> i) & 1) << self.n
            self.n += 1

    def bytes(self):
        return self.acc.to_bytes((self.n + 7) // 8, "little")


def read_transforms(src_dir_c):
    import re
    t = open(os.path.join(src_dir_c, "transform.c")).read()
    ps_src = t[t.index("kPrefixSuffix[217] ="):t.index(";", t.index("kPrefixSuffix[217]"))]
    ps_src = re.sub(r"/\*.*?\*/", "", ps_src, flags=re.S)
    return t, ps_src


def put_complex_code(b, alphabet, used):
    """Write a prefix code of `alphabet` symbols where the symbols in `used` (a power of two of
    them) share one code length; returns {symbol: (code, length)}."""
    used = sorted(used)
    length = max(1, (len(used) - 1).bit_length())
    assert len(used) == 1 << length
    b.put(0, 2)  # complex code, no skipped code length codes
    # code length code: symbols 0 and `length` get one bit each
    lens = {0: 1, length: 1}
    last = max(CL_ORDER.index(0), CL_ORDER.index(length))  # the decoder stops once the space is used up
    for idx in CL_ORDER[:last + 1]:
        v = lens.get(idx, 0)
        for ix in range(16):
            if CL_PVAL[ix] == v:
                b.put(ix & ((1 << CL_PLEN[ix]) - 1), CL_PLEN[ix])
                break
    # the two code length symbols are 0 -> code 0 and `length` -> code 1; the lengths are
    # written up to the last used symbol, where the code space is full
    codes = {}
    for s in range(max(used) + 1):
        if s in used:
            b.put_code(1, 1)
        else:
            b.put_code(0, 1)
    for i, s in enumerate(used):
        codes[s] = (i, length)
    return codes


def distance_code(d):
    """(symbol, extra bits count, extra value) for distance d with NPOSTFIX = NDIRECT = 0."""
    code = 16
    bits = 1
    half = 0
    while True:
        base = ((2 + half) << bits) - 4 + 1
        if base <= d < base + (1 << bits):
            return code, bits, d - base
        code += 1
        bits += half
        half ^= 1


def main():
    out, dictfile = sys.argv[1], sys.argv[2]
    d = open(dictfile, "rb").read()
    # transform table through the reference decoder's own data: take it from the C source next to us
    csrc = os.environ.get("BROTLI_C_COMMON")
    if csrc is None:
        raise SystemExit("set BROTLI_C_COMMON to google/brotli c/common (for transform.c)")
    import re
    t = open(os.path.join(csrc, "transform.c")).read()
    ps_src = t[t.index("kPrefixSuffix[217] ="):t.index(";", t.index("kPrefixSuffix[217]"))]
    ps_src = re.sub(r"/\*.*?\*/", "", ps_src, flags=re.S)
    lits = re.findall(r'"((?:[^"\\]|\\.)*)"', ps_src)

    def unesc(s):
        r = bytearray()
        i = 0
        while i < len(s):
            c = s[i]
            if c != "\\":
                r += c.encode("latin-1")
                i += 1
                continue
            i += 1
            c = s[i]
            if c == "x":
                j = i + 1
                h = ""
                while j < len(s) and s[j] in "0123456789abcdefABCDEF" and len(h) < 2:
                    h += s[j]
                    j += 1
                r.append(int(h, 16))
                i = j
            elif c in "01234567":
                j = i
                o = ""
                while j < len(s) and s[j] in "01234567" and len(o) < 3:
                    o += s[j]
                    j += 1
                r.append(int(o, 8))
                i = j
            else:
                r.append({"n": 10, "t": 9, '"': 34, "'": 39, "\\": 92}[c])
                i += 1
        return bytes(r)

    ps = b"".join(unesc(x) for x in lits) + b"\0"
    pmap = [int(x, 16) for x in re.findall(r"0x[0-9A-Fa-f]+", re.search(r"kPrefixSuffixMap\[50\] = \{(.*?)\};", t, re.S).group(1))]
    td = re.search(r"kTransformsData\[\] = \{(.*?)\};", t, re.S).group(1)
    names = {"IDENTITY": 0, "UPPERCASE_FIRST": 10, "UPPERCASE_ALL": 11}
    for k in range(1, 10):
        names["OMIT_LAST_%d" % k] = k
        names["OMIT_FIRST_%d" % k] = 11 + k
    rows = [(int(a), names[b2], int(c)) for a, b2, c in re.findall(r"(\d+),\s*BROTLI_TRANSFORM_(\w+),\s*(\d+)", td)]
    assert len(rows) == 121

    offs = [0] * 25
    for L in range(4, 24):
        offs[L + 1] = offs[L] + L * (1 << SIZE_BITS[L])

    def word(L, w):
        return d[offs[L] + w * L: offs[L] + (w + 1) * L]

    def upper(buf, i):
        c = buf[i]
        if c < 192:
            if 97 <= c <= 122:
                buf[i] = c ^ 32
            return 1
        if c < 224:
            if i + 1 < len(buf):
                buf[i + 1] ^= 32
            return 2
        if i + 2 < len(buf):
            buf[i + 2] ^= 5
        return 3

    def transform(w, idx):
        pre, typ, suf = rows[idx]
        o = bytearray(ps[pmap[pre] + 1: pmap[pre] + 1 + ps[pmap[pre]]])
        n = len(w)
        if typ <= 9:
            w = w[:max(0, n - typ)]
        elif typ >= 12:
            w = w[typ - 11:]
        start = len(o)
        o += w
        if typ == 10 and len(w) > 0:
            upper(o, start)
        elif typ == 11:
            i = start
            while i < len(o):
                i += upper(o, i)
        o += ps[pmap[suf] + 1: pmap[suf] + 1 + ps[pmap[suf]]]
        return bytes(o)

    rnd = random.Random(7)
    cmds = []  # (copy length, distance)
    produced = 0
    total = 0
    lengths = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 22, 24]
    for idx in range(121):
        for L in rnd.sample(lengths, 6):
            w = rnd.randrange(1 << SIZE_BITS[L])
            res = transform(word(L, w), idx)
            if len(res) == 0:
                continue
            dist = min(produced, (1 << 22) - 16) + 1 + w + (idx << SIZE_BITS[L])
            cmds.append((L, dist))
            produced += len(res)
    mlen = produced
    assert mlen < 65536 * 16

    b = Bits()
    b.put(1, 1)
    b.put(5, 3)            # WBITS = 17 + 5 = 22
    b.put(1, 1)            # ISLAST
    b.put(0, 1)            # ISLASTEMPTY
    nib = 4 if (mlen - 1) < 65536 else 5
    b.put(nib - 4, 2)
    b.put(mlen - 1, 4 * nib)
    b.put(0, 3)            # one block type in each category
    b.put(0, 2)            # NPOSTFIX
    b.put(0, 4)            # NDIRECT
    b.put(0, 2)            # context mode of the literal block type
    b.put(0, 1)            # one literal tree
    b.put(0, 1)            # one distance tree
    # literal tree: simple code with the single symbol 0
    b.put(1, 2)
    b.put(0, 2)
    b.put(0, 8)
    # command tree: 16 symbols (insert code 0, copy codes 2..12 plus padding), all one length
    def cmd_symbol(L):
        cc = max(c for c in range(24) if CPY_OFF[c] <= L)
        cell = 2 if cc < 8 else 3
        return cell * 64 + (cc % 8), cc
    used = set(cmd_symbol(L)[0] for L in lengths)
    pad = [s for s in range(128, 704) if s not in used and s % 8 < 7]
    while len(used) & (len(used) - 1):
        used.add(pad.pop(0))
    while len(used) < 16:
        used.add(pad.pop(0))
        used.add(pad.pop(0))
    cmd_codes = put_complex_code(b, 704, used)
    # distance tree: all 64 symbols
    dist_codes = put_complex_code(b, 64, set(range(64)))
    for L, dist in cmds:
        sym, cc = cmd_symbol(L)
        code, ln = cmd_codes[sym]
        b.put_code(code, ln)
        b.put(L - CPY_OFF[cc], CPY_BITS[cc])
        dsym, dbits, dextra = distance_code(dist)
        code, ln = dist_codes[dsym]
        b.put_code(code, ln)
        b.put(dextra, dbits)
    stream = b.bytes()
    raw = brotli.decompress(stream)
    assert len(raw) == mlen, (len(raw), mlen)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "transforms.br"), "wb").write(stream)
    open(os.path.join(out, "transforms.raw"), "wb").write(raw)
    print("transforms.br", len(stream), "bytes; transforms.raw", len(raw), "bytes;", len(cmds), "dictionary references")


main()