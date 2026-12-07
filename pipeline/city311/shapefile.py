"""Read area outlines from a zipped ESRI shapefile, in pure Python.

Some cities publish their wards only as a zipped shapefile (Somerville's is from 2017). This
reads just what an outline needs: polygon rings from the .shp, one name column from the .dbf,
and the projection from the .prj, turned back into longitude and latitude. Only geographic
coordinates and Lambert Conformal Conic (every state-plane zone in the cities read here) are
understood; anything else stops with a plain error rather than drawing a wrong map.

No request data is involved: these are public lines on a map.
"""
from __future__ import annotations

import io
import math
import re
import struct
import zipfile

from .net import SourceError


def _member(z: zipfile.ZipFile, ext: str) -> bytes:
    names = [n for n in z.namelist() if n.lower().endswith(ext) and not n.startswith("__MACOSX")]
    if len(names) != 1:
        raise SourceError(f"Expected one {ext} file in the zip, found {len(names)}.")
    return z.read(names[0])


def read_dbf(data: bytes) -> list[dict[str, str]]:
    """Records of a dBASE III table, every value as trimmed text."""
    count, header_len, record_len = struct.unpack("<IHH", data[4:12])
    fields, pos = [], 32
    while data[pos] != 0x0D:
        name = data[pos:pos + 11].split(b"\0")[0].decode("latin-1")
        fields.append((name, data[pos + 16]))
        pos += 32
    rows = []
    for i in range(count):
        rec = data[header_len + i * record_len: header_len + (i + 1) * record_len]
        if rec[:1] == b"*":
            continue  # deleted
        row, off = {}, 1
        for name, size in fields:
            row[name] = rec[off:off + size].decode("latin-1").strip()
            off += size
        rows.append(row)
    return rows


def read_shp(data: bytes) -> list[list[list[tuple[float, float]]]]:
    """Each record's rings, in the file's own coordinates. Polygons (type 5, 15, 25) only."""
    shape_type = struct.unpack("<i", data[32:36])[0]
    if shape_type not in (5, 15, 25):
        raise SourceError(f"The shapefile holds shape type {shape_type}, not polygons.")
    out, pos = [], 100
    while pos + 8 <= len(data):
        length = struct.unpack(">i", data[pos + 4:pos + 8])[0] * 2
        rec = data[pos + 8:pos + 8 + length]
        pos += 8 + length
        if struct.unpack("<i", rec[:4])[0] == 0:
            out.append([])  # a null shape keeps its place, so records line up with the table
            continue
        n_parts, n_points = struct.unpack("<ii", rec[36:44])
        parts = list(struct.unpack(f"<{n_parts}i", rec[44:44 + 4 * n_parts])) + [n_points]
        base = 44 + 4 * n_parts
        pts = [struct.unpack("<2d", rec[base + 16 * k: base + 16 * k + 16]) for k in range(n_points)]
        out.append([pts[parts[k]:parts[k + 1]] for k in range(n_parts)])
    return out


class Projection:
    """Turns a .prj's coordinates back into (longitude, latitude) on the same datum."""

    def __init__(self, wkt: str):
        self.wkt = wkt
        params = {k.lower(): float(v) for k, v in re.findall(r'PARAMETER\["([^"]+)",\s*([-\d.eE+]+)\]', wkt)}
        if not wkt.startswith("PROJCS"):
            self.kind = "geographic"
            return
        proj = re.search(r'PROJECTION\["([^"]+)"\]', wkt)
        if not proj or "lambert_conformal_conic" not in proj.group(1).lower():
            raise SourceError(f"Outlines in projection {proj.group(1) if proj else '?'} cannot be read here.")
        self.kind = "lcc"
        sph = re.search(r'SPHEROID\["[^"]*",\s*([\d.]+),\s*([\d.]+)\]', wkt)
        a, inv_f = float(sph.group(1)), float(sph.group(2))
        f = 1 / inv_f
        self.e = math.sqrt(2 * f - f * f)
        self.a = a
        unit = re.findall(r'UNIT\["[^"]*",\s*([\d.eE+-]+)\]', wkt)[-1]
        self.to_m = float(unit)
        self.fe, self.fn = params["false_easting"] * self.to_m, params["false_northing"] * self.to_m
        lon0 = math.radians(params["central_meridian"])
        lat0 = math.radians(params.get("latitude_of_origin", params.get("latitude_of_center", 0.0)))
        sp1 = math.radians(params["standard_parallel_1"])
        sp2 = math.radians(params.get("standard_parallel_2", params["standard_parallel_1"]))
        m = lambda p: math.cos(p) / math.sqrt(1 - (self.e * math.sin(p)) ** 2)
        t = lambda p: math.tan(math.pi / 4 - p / 2) / ((1 - self.e * math.sin(p)) / (1 + self.e * math.sin(p))) ** (self.e / 2)
        self.n = (math.log(m(sp1)) - math.log(m(sp2))) / (math.log(t(sp1)) - math.log(t(sp2))) if sp1 != sp2 else math.sin(sp1)
        self.F = m(sp1) / (self.n * t(sp1) ** self.n)
        self.rho0 = a * self.F * t(lat0) ** self.n
        self.lon0 = lon0

    def lonlat(self, x: float, y: float) -> tuple[float, float]:
        if self.kind == "geographic":
            return x, y
        # Snyder, Map Projections: A Working Manual (1987), equations 15-9 and 7-9.
        x, y = x * self.to_m - self.fe, self.rho0 - (y * self.to_m - self.fn)
        rho = math.copysign(math.hypot(x, y), self.n)
        theta = math.atan2(x, y) if self.n > 0 else math.atan2(-x, -y)
        t = (rho / (self.a * self.F)) ** (1 / self.n)
        lat = math.pi / 2 - 2 * math.atan(t)
        for _ in range(15):
            es = self.e * math.sin(lat)
            nxt = math.pi / 2 - 2 * math.atan(t * ((1 - es) / (1 + es)) ** (self.e / 2))
            if abs(nxt - lat) < 1e-12:
                break
            lat = nxt
        return math.degrees(theta / self.n + self.lon0), math.degrees(lat)


def read_zip(blob: bytes, name_field: str) -> list[tuple[dict, dict]]:
    """(properties, GeoJSON polygon geometry) per record, in longitude and latitude."""
    z = zipfile.ZipFile(io.BytesIO(blob))
    proj = Projection(_member(z, ".prj").decode("latin-1"))
    rows = read_dbf(_member(z, ".dbf"))
    shapes = read_shp(_member(z, ".shp"))
    if len(rows) != len(shapes):
        raise SourceError(f"The shapefile has {len(shapes)} shapes but {len(rows)} table rows.")
    if rows and name_field not in rows[0]:
        raise SourceError(f"The shapefile has no column {name_field!r}; it has {', '.join(rows[0])}.")
    out = []
    for props, rings in zip(rows, shapes):
        if rings:
            coords = [[list(proj.lonlat(x, y)) for x, y in ring] for ring in rings]
            out.append((props, {"type": "Polygon", "coordinates": coords}))
    return out
