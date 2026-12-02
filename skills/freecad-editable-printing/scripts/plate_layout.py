"""Bed bounds and plate grid shared by the launcher and the FreeCAD worker. Standard library only."""
import json
import math


def printable_bounds(m, resolve):
    """(xmin, xmax, ymin, ymax) of the machine profile's printable area; defaults to 256 mm square."""
    b = m.get('bambu', {})
    area = []
    if b.get('machine'):
        area = json.loads(resolve(b['machine']).read_text(encoding='utf-8-sig')).get('printable_area') or []
    pts = [tuple(float(c) for c in (p.split('x') if isinstance(p, str) else p)) for p in area] or [(0, 0), (256, 256)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def plate_origin(plate, count, m, resolve):
    """Bed origin of a one-based plate, matching the slicer's layout of `count` plates.

    Plates fill a grid of ceil(sqrt(count)) columns along +x, then continue on rows along -y.
    The spacing is the printable size plus a fifth of it unless the manifest overrides it.
    """
    bambu = m.get('bambu', {})
    xmin, xmax, ymin, ymax = printable_bounds(m, resolve)
    stride_x = bambu.get('plate_stride', (xmax - xmin) * 1.2)
    stride_y = bambu.get('plate_stride_y', (ymax - ymin) * 1.2)
    columns = math.isqrt(count - 1) + 1
    row, column = divmod(plate - 1, columns)
    return column * float(stride_x), -row * float(stride_y)
