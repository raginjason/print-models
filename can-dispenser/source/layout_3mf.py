"""Lays the parts of a 3MF side by side on the plate.

SolidCraft's 3MF export lays each body on its print face with its centre of mass over the
origin, so the parts land on top of each other. This moves each item so the parts sit in a
row along Y, GAP mm apart, the whole row centred on the origin, and rewrites the file with
fixed timestamps so a rebuild gives the same bytes.

    python3 layout_3mf.py ../print/can-dispenser.3mf
"""
import re, sys, zipfile

GAP = 10.0  # mm between parts on the plate


def main(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        files = {n: z.read(n) for n in names}
    model_name = next(n for n in names if n.endswith('.model'))
    model = files[model_name].decode('utf-8')

    # x/y bounds of each object's vertices, as written (before its item transform)
    bounds = {}
    for m in re.finditer(r'<object id="(\d+)".*?</object>', model, re.S):
        xs, ys = [], []
        for v in re.finditer(r'<vertex x="([-\d.eE+]+)" y="([-\d.eE+]+)"', m.group(0)):
            xs.append(float(v.group(1))); ys.append(float(v.group(2)))
        bounds[m.group(1)] = (min(xs), max(xs), min(ys), max(ys))

    items = re.findall(r'<item objectid="(\d+)"[^>]*/>', model)
    total = sum(bounds[i][3] - bounds[i][2] for i in items) + GAP * (len(items) - 1)
    y = -total / 2
    placed = {}
    for i in items:
        x0, x1, y0, y1 = bounds[i]
        dx = -(x0 + x1) / 2
        dy = y - y0
        placed[i] = '1 0 0 0 1 0 0 0 1 %.2f %.2f 0' % (dx, dy)
        y += (y1 - y0) + GAP

    def item(m):
        return '<item objectid="%s" transform="%s"/>' % (m.group(1), placed[m.group(1)])
    model = re.sub(r'<item objectid="(\d+)"[^>]*/>', item, model)
    files[model_name] = model.encode('utf-8')

    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in names:
            info = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, files[n])
    width = max(bounds[i][1] - bounds[i][0] for i in items)
    print('3MF layout: %d parts, plate area used %.1f x %.1f mm' % (len(items), width, total))


if __name__ == '__main__':
    main(sys.argv[1])
