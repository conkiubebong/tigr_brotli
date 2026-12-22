"""Write tests/vectors.tg: small Brotli streams for the unit tests of tigr_brotli.

Needs:  pip install brotli
Run:    python make_test_vectors.py OUTFILE TRANSFORMS_BR
TRANSFORMS_BR is transforms.br from make_transform_vector.py.
"""
import random
import sys

import brotli

OUT, TRANSFORMS = sys.argv[1], sys.argv[2]


def digest(data):
    h = 0
    for b in data:
        h = (h * 31 + b) % 1000000007
    return h


def lst(name, data, per=24):
    lines = [name + ": list[int] = ["]
    for i in range(0, len(data), per):
        lines.append("    " + ", ".join(str(x) for x in data[i:i + per]) + ",")
    lines.append("]")
    return "\n".join(lines)


class Bits:
    def __init__(self):
        self.acc = 0
        self.n = 0

    def put(self, value, count):
        for i in range(count):
            self.acc |= ((value >> i) & 1) << self.n
            self.n += 1

    def align(self):
        self.n = (self.n + 7) // 8 * 8

    def bytes(self):
        return self.acc.to_bytes((self.n + 7) // 8, "little")


rnd = random.Random(99)
sentences = [
    "The information about the people and the government was not available between the time of the first release and the last one.",
    "Download the latest version of the program from the home page, because the system will work better with the new software.",
    "<html><head><title>Welcome</title></head><body><p>Hello world, this is a simple page with some text.</p></body></html>",
    "Because of the changes, every member of the community should read the following message before the next meeting.",
]
text = (" ".join(sentences) + "\n") * 2
text = text.encode()
assert text.isascii()

out = ['"""Test vectors made by tests/reference/python/make_test_vectors.py with the reference encoder."""', ""]
out.append(lst("V_EMPTY", brotli.compress(b"")))
out.append(lst("V_ONE", brotli.compress(b"A", quality=11)))
out.append("TEXT_EXPECT: str = " + repr(text.decode()))
out.append(lst("V_TEXT", brotli.compress(text, quality=11, lgwin=16)))
out.append(lst("V_TEXT_Q1", brotli.compress(text, quality=1, lgwin=16)))
raw = bytes(rnd.randrange(256) for _ in range(80))
out.append(lst("RAW_EXPECT", raw))
out.append(lst("V_RAW", brotli.compress(raw, quality=0)))
c = brotli.Compressor(quality=6, lgwin=12)
parts = [c.process(b"abc" * 40), c.flush(), c.process(b"xyz" * 25), c.flush(), c.process(b"abc" * 10), c.finish()]
flush_expect = b"abc" * 40 + b"xyz" * 25 + b"abc" * 10
out.append("FLUSH_LEN: int = %d" % len(flush_expect))
out.append("FLUSH_HASH: int = %d" % digest(flush_expect))
out.append(lst("V_FLUSH", b"".join(parts)))
tr = open(TRANSFORMS, "rb").read()
tr_raw = brotli.decompress(tr)
out.append("TRANSFORMS_LEN: int = %d" % len(tr_raw))
out.append("TRANSFORMS_HASH: int = %d" % digest(tr_raw))
out.append(lst("V_TRANSFORMS", tr))
wtext = (text * 12)[:5000] + bytes(rnd.randrange(32, 127) for _ in range(500)) + text * 3
wvec = brotli.compress(wtext, quality=9, lgwin=10)
out.append("WINDOW10_LEN: int = %d" % len(wtext))
out.append("WINDOW10_HASH: int = %d" % digest(wtext))
out.append(lst("V_WINDOW10", wvec))
# hand-made streams: a metadata block, then an uncompressed block, then the last (empty) block
b = Bits()
b.put(0, 1)                    # window bits 16
b.put(0, 1); b.put(3, 2); b.put(0, 1); b.put(1, 2); b.put(4, 8)   # metadata block of 5 bytes
b.align()
meta = b.bytes() + bytes([1, 2, 3, 4, 5])
b2 = Bits()
b2.put(0, 1); b2.put(0, 2); b2.put(2, 16); b2.put(1, 1)            # uncompressed block of 3 bytes
b2.align()
unc = b2.bytes() + b"xyz"
b3 = Bits()
b3.put(1, 1); b3.put(1, 1)                                         # last, empty
meta_stream = meta + unc + b3.bytes()
out.append(lst("V_METADATA", meta_stream))
assert brotli.decompress(meta_stream) == b"xyz"
open(OUT, "w", newline="\n").write("\n\n".join(out) + "\n")
print("wrote", OUT)