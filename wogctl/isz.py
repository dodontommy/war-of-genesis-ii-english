"""Decode UltraISO .isz images (unencrypted, single or multi-segment) to plain .iso.

Layout: 64-byte header; segment table and chunk pointer table, both XOR'd with B6 8C A5 DE;
then chunks (0 = zeros, 1 = raw, 2 = zlib, 3 = bzip2). Extra segment files (.i01, .i02, ...)
each start with their own header, which the segment table lets us skip.
"""
import bz2
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

KEY = bytes([0xB6, 0x8C, 0xA5, 0xDE])
HEADER = struct.Struct("<4sBbIHIbqIIBbIII")


class IszError(ValueError):
    pass


@dataclass(frozen=True)
class IszHeader:
    sector_size: int
    total_sectors: int
    has_password: bool
    nblocks: int
    block_size: int
    ptr_len: int
    ptr_offs: int
    seg_offs: int
    data_offs: int


@dataclass(frozen=True)
class Segment:
    size: int
    nchunks: int
    first_chunk: int
    chunk_offs: int
    left_size: int


def unxor(data: bytes) -> bytes:
    return bytes(b ^ KEY[i % 4] for i, b in enumerate(data))


def parse_header(raw: bytes) -> IszHeader:
    if raw[:4] != b"IsZ!":
        raise IszError("not an ISZ image (missing IsZ! signature)")
    (_sig, _hsize, _ver, _vsn, sect, total, pw, _segsize, nblocks, block, ptr_len, _segno,
     ptr_offs, seg_offs, data_offs) = HEADER.unpack_from(raw, 0)
    return IszHeader(sect, total, bool(pw), nblocks, block, ptr_len, ptr_offs, seg_offs, data_offs)


def parse_segments(raw: bytes, hdr: IszHeader) -> list[Segment]:
    if hdr.seg_offs == 0:
        return [Segment(len(raw), hdr.nblocks, 0, hdr.data_offs, 0)]
    table = unxor(raw[hdr.seg_offs:hdr.ptr_offs])
    segs = []
    for off in range(0, len(table) - 23, 24):
        size, n, first, offs, left = struct.unpack_from("<qiiii", table, off)
        if size == 0:
            break
        segs.append(Segment(size, n, first, offs, left))
    return segs


def parse_pointers(raw: bytes, hdr: IszHeader) -> list[tuple[int, int]]:
    """(kind, compressed length) per chunk."""
    table = unxor(raw[hdr.ptr_offs:hdr.ptr_offs + hdr.nblocks * hdr.ptr_len])
    bits = hdr.ptr_len * 8
    out = []
    for i in range(hdr.nblocks):
        v = int.from_bytes(table[i * hdr.ptr_len:(i + 1) * hdr.ptr_len], "little")
        out.append((v >> (bits - 2), v & ((1 << (bits - 2)) - 1)))
    return out


def decode(first: Path, out: Path) -> int:
    first = Path(first)
    raw = first.read_bytes()
    hdr = parse_header(raw)
    if hdr.has_password:
        raise IszError("password-protected ISZ images are not supported")
    segs = parse_segments(raw, hdr)
    ptrs = parse_pointers(raw, hdr)
    stream = bytearray(raw[hdr.data_offs:])
    for i in range(1, len(segs)):
        part = first.with_suffix(f".i{i:02d}")
        if not part.exists():
            raise IszError(f"missing segment file {part.name}")
        stream += part.read_bytes()[segs[i].chunk_offs - segs[i - 1].left_size:]
    total = hdr.total_sectors * hdr.sector_size
    pos = written = 0
    with open(out, "wb") as o:
        for n, (kind, length) in enumerate(ptrs):
            want = min(hdr.block_size, total - n * hdr.block_size)
            chunk = bytes(stream[pos:pos + length])
            pos += length
            if kind == 0:
                data = bytes(want)
            elif kind == 1:
                data = chunk
            elif kind == 2:
                data = zlib.decompress(chunk)
            else:
                data = bz2.decompress(chunk if chunk[:3] == b"BZh" else b"BZh" + chunk[3:])
            if len(data) != want:
                raise IszError(f"chunk {n}: got {len(data)} bytes, expected {want}")
            o.write(data)
            written += len(data)
    return written
