import bz2
import random
import struct
import zlib
from pathlib import Path

import pytest

from wogctl import isz

KEY = bytes([0xB6, 0x8C, 0xA5, 0xDE])
BLOCK = 4096


def xor(b: bytes) -> bytes:
    return bytes(x ^ KEY[i % 4] for i, x in enumerate(b))


def sample_iso() -> bytes:
    """10 full blocks (block 4 all zeros) plus a half block, so the last chunk is short."""
    rnd = random.Random(1)
    blocks = [bytes(BLOCK) if n == 4 else bytes(rnd.getrandbits(8) for _ in range(BLOCK)) for n in range(10)]
    return b"".join(blocks) + bytes(rnd.getrandbits(8) for _ in range(2048))


def make_isz(path: Path, iso: bytes, split: bool = False, seg_table: bool = True,
             bz_magic: bool = False, password: bool = False) -> Path:
    """Write a synthetic ISZ holding `iso`. split=True puts the stream in .isz + .i01, cutting chunk 2 in half."""
    sect = 2048
    chunks, ptrs = [], []
    for n in range(0, len(iso), BLOCK):
        c = iso[n:n + BLOCK]
        k = n // BLOCK
        if c == bytes(len(c)):
            data, kind = b"", 0
        elif k % 3 == 0:
            data, kind = zlib.compress(c), 2
        elif k % 3 == 1:
            data, kind = c, 1
        else:
            data = bz2.compress(c)
            if not bz_magic:
                data = b"\0\0\0" + data[3:]
            kind = 3
        chunks.append(data)
        ptrs.append((kind << 22) | len(data))
    stream = b"".join(chunks)
    cut = len(chunks[0]) + len(chunks[1]) + len(chunks[2]) // 2 if split else len(stream)
    first, rest = stream[:cut], stream[cut:]
    left = (len(chunks[0]) + len(chunks[1]) + len(chunks[2]) - cut) if split else 0
    nsegs = 2 if split else 1
    seg_offs = 64 if seg_table else 0
    ptr_offs = 64 + (nsegs + 1) * 24 if seg_table else 64
    ptr_table = xor(b"".join(p.to_bytes(3, "little") for p in ptrs))
    data_offs = ptr_offs + len(ptr_table)
    segs = b""
    if seg_table:
        segs = struct.pack("<qiiii", data_offs + len(first), len(chunks), 0, data_offs, left)
        if split:
            segs += struct.pack("<qiiii", 64 + len(rest), 0, 0, 64 + left, 0)
        segs = xor(segs + bytes(24))
    header = struct.pack("<4sBbIHIbqIIBbIII", b"IsZ!", 64, 1, 0, sect, len(iso) // sect, int(password), 0,
                         len(chunks), BLOCK, 3, 0, ptr_offs, seg_offs, data_offs).ljust(64, b"\0")
    path.write_bytes(header + segs + ptr_table + first)
    if split:
        path.with_suffix(".i01").write_bytes(bytes(64) + rest)
    return path


def test_decode_single_segment(tmp_path):
    iso = sample_iso()
    out = tmp_path / "out.iso"
    assert isz.decode(make_isz(tmp_path / "a.isz", iso), out) == len(iso)
    assert out.read_bytes() == iso


def test_decode_split_segments_with_straddling_chunk(tmp_path):
    iso = sample_iso()
    out = tmp_path / "out.iso"
    isz.decode(make_isz(tmp_path / "a.isz", iso, split=True), out)
    assert out.read_bytes() == iso


def test_decode_without_segment_table(tmp_path):
    iso = sample_iso()
    out = tmp_path / "out.iso"
    isz.decode(make_isz(tmp_path / "a.isz", iso, seg_table=False), out)
    assert out.read_bytes() == iso


def test_bzip2_chunk_with_magic_kept(tmp_path):
    iso = sample_iso()
    out = tmp_path / "out.iso"
    isz.decode(make_isz(tmp_path / "a.isz", iso, bz_magic=True), out)
    assert out.read_bytes() == iso


def test_rejects_wrong_signature(tmp_path):
    p = tmp_path / "bad.isz"
    p.write_bytes(b"NOPE" + bytes(100))
    with pytest.raises(isz.IszError, match="signature"):
        isz.decode(p, tmp_path / "o.iso")


def test_rejects_password_protected(tmp_path):
    with pytest.raises(isz.IszError, match="password"):
        isz.decode(make_isz(tmp_path / "a.isz", sample_iso(), password=True), tmp_path / "o.iso")


def test_missing_segment_file(tmp_path):
    p = make_isz(tmp_path / "a.isz", sample_iso(), split=True)
    p.with_suffix(".i01").unlink()
    with pytest.raises(isz.IszError, match="missing segment"):
        isz.decode(p, tmp_path / "o.iso")
