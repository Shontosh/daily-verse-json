"""Manage the online wallpapers of the app (data/wallpapers/).

    python scripts/wallpapers.py add picture.jpg --id lily_field --group easter --name "Lily field"
    python scripts/wallpapers.py add picture.jpg --id manger --group christmas --name "Manger" --from 2027-11-28
    python scripts/wallpapers.py remove lily_field
    python scripts/wallpapers.py check

`--from` is the first day the app shows it (default: today), so seasonal sets
can be pushed early. "New" stays on it for 30 days. Never replace the picture
behind an existing id: phones keep the one they have. Use a new id instead.

Only add pictures you made yourself or hold a licence for that allows use in
a paid app. Needs Pillow.
"""
import argparse, datetime, io, json, pathlib, re, sys

from PIL import Image, ImageOps

DIR = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'wallpapers'
CATALOG = DIR / 'catalog.json'
GROUPS = ['faith', 'easter', 'christmas', 'nature', 'night', 'simple']
FULL, THUMB = (1080, 1920), (540, 960)
MAX_KB = 480


def load():
    return json.loads(CATALOG.read_text('utf-8')) if CATALOG.exists() else {'version': 1, 'items': []}


def save(data):
    DIR.mkdir(parents=True, exist_ok=True)
    CATALOG.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', 'utf-8', newline='\n')


def jpeg(img, limit_kb, quality=88):
    while True:
        out = io.BytesIO()
        img.save(out, 'JPEG', quality=quality, optimize=True, progressive=True)
        if out.tell() <= limit_kb * 1024 or quality <= 60:
            return out.getvalue()
        quality -= 4


def tone(img, box, dark):
    """Average colour of a part, darkened: shown while the picture loads."""
    r, g, b = img.crop(box).resize((1, 1), Image.BOX).getpixel((0, 0))
    return '#%02X%02X%02X' % tuple(int(x * dark) for x in (r, g, b))


def add(a):
    data = load()
    if not re.fullmatch(r'[a-z0-9_]{2,40}', a.id):
        sys.exit('The id may only have small letters, digits and _')
    if a.id.endswith('_t') or a.id.startswith('my_photo'):
        sys.exit('That id is reserved')
    if any(i['id'] == a.id for i in data['items']):
        sys.exit(f'{a.id} exists already; use a new id')
    datetime.date.fromisoformat(a.start)
    img = ImageOps.exif_transpose(Image.open(a.picture)).convert('RGB')
    if img.width < FULL[0] or img.height < FULL[1]:
        print(f'Warning: {img.width}x{img.height} is small, it may look soft')
    img = ImageOps.fit(img, FULL, Image.LANCZOS)
    DIR.mkdir(parents=True, exist_ok=True)
    full, thumb = jpeg(img, MAX_KB), jpeg(img.resize(THUMB, Image.LANCZOS), 70, 80)
    (DIR / f'{a.id}.jpg').write_bytes(full)
    (DIR / f'{a.id}_t.jpg').write_bytes(thumb)
    data['items'].append({
        'id': a.id, 'name': a.name, 'group': a.group, 'from': a.start,
        'wash': [tone(img, (0, 0, 1080, 960), .9), tone(img, (0, 960, 1080, 1920), .7)],
        'ink': a.ink, 'mute': a.mute,
    })
    save(data)
    print(f'{a.id}: {len(full) // 1024} KB, preview {len(thumb) // 1024} KB')


def remove(a):
    data = load()
    data['items'] = [i for i in data['items'] if i['id'] != a.id]
    save(data)
    for name in (f'{a.id}.jpg', f'{a.id}_t.jpg'):
        (DIR / name).unlink(missing_ok=True)


def check(_):
    items, bad = load()['items'], []
    ids = [i['id'] for i in items]
    for i in items:
        for name, size in ((f"{i['id']}.jpg", FULL), (f"{i['id']}_t.jpg", THUMB)):
            f = DIR / name
            if not f.exists() or Image.open(f).size != size:
                bad.append(f'{name} is missing or has the wrong size')
        if i['group'] not in GROUPS:
            bad.append(f"{i['id']}: unknown group {i['group']}")
    bad += [f'{x} is listed twice' for x in set(ids) if ids.count(x) > 1]
    bad += [f'{f.name} is not listed' for f in DIR.glob('*.jpg') if re.sub(r'_t$', '', f.stem) not in ids]
    print('\n'.join(bad) or f'{len(items)} wallpapers, all fine')
    sys.exit(bool(bad))


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(required=True)
q = sub.add_parser('add'); q.set_defaults(run=add)
q.add_argument('picture'); q.add_argument('--id', required=True); q.add_argument('--name', required=True)
q.add_argument('--group', required=True, choices=GROUPS)
q.add_argument('--from', dest='start', default=datetime.date.today().isoformat())
q.add_argument('--ink', default='#FFFAF0', help='colour of the verse'); q.add_argument('--mute', default='#F0E2C8', help='colour of the reference')
q = sub.add_parser('remove'); q.set_defaults(run=remove); q.add_argument('id')
q = sub.add_parser('check'); q.set_defaults(run=check)
if __name__ == '__main__':
    a = p.parse_args(); a.run(a)