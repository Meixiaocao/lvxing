# -*- coding: utf-8 -*-
"""下载两张真实地图底图（可复现），零运行时外链（构建时内嵌为 data:）。

用法：python tools/fetch_map.py
输出：
  tools/map.jpg        芒市城区底图  z=14  7x5 瓦片（约 15.7km x 11.1km）  ≤450KB
  tools/region.jpg     贵阳—芒市区域底图 z=8 6x4 瓦片（约 8.4° x 5.1°）     ≤150KB
  tools/map_meta.json  瓦片数 / 范围 / 尺寸 / bbox / gpx 投影 / 字节数
瓦片总数 ≤ 80，瓦片源 Esri World Street Map（带 UA）。
"""
import io, json, math, os, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, '_tilecache')
UA = {'User-Agent': 'shenghuo-trip-page/1.0'}
TILE_URL = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}'

# 瓦片范围（由 bbox 推出，见下方）
CITY = dict(name='map.jpg', z=14, tx0=12675, tx1=12681, ty0=7043, ty1=7047,
            out_w=1440, max_bytes=450 * 1024, q0=82)
# 区域图：95.625E–106.875E，27.059N–21.943N（贵阳 26.65,106.63 / 芒市 24.40,98.53 / 瑞丽 24.0,97.85 均在内）
REGION = dict(name='region.jpg', z=8, tx0=197, tx1=203, ty0=108, ty1=111,
              out_w=900, max_bytes=150 * 1024, q0=80)


def gpx(lat, lon, z):
    n = 256 * (2 ** z)
    x = (lon + 180.0) / 360.0 * n
    r = math.radians(lat)
    y = (1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0 * n
    return x, y


def lat_of_ty(ty, z):
    n = 256 * (2 ** z)
    v = 1.0 - 2.0 * (ty * 256) / n
    return math.degrees(math.atan(math.sinh(math.pi * v)))


def lon_of_tx(tx, z):
    return (tx * 256) / (256 * (2 ** z)) * 360.0 - 180.0


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def get_tile(z, x, y):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, f'{z}_{x}_{y}.tile')
    if os.path.exists(p) and os.path.getsize(p) > 200:
        return open(p, 'rb').read()
    url = TILE_URL.format(z=z, x=x, y=y)
    last = None
    for attempt in range(3):
        try:
            data = fetch(url)
            if len(data) > 200:
                open(p, 'wb').write(data)
                return data
            last = f'{len(data)}B'
        except Exception as e:  # noqa
            last = str(e)
            time.sleep(0.6)
    raise RuntimeError(f'tile {z}/{x}/{y} failed: {last}')


def build_one(spec, Image):
    z, tx0, tx1, ty0, ty1 = spec['z'], spec['tx0'], spec['tx1'], spec['ty0'], spec['ty1']
    w_tiles, h_tiles = tx1 - tx0 + 1, ty1 - ty0 + 1
    n_tiles = w_tiles * h_tiles
    canvas = Image.new('RGB', (w_tiles * 256, h_tiles * 256), (240, 236, 229))
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            data = get_tile(z, tx, ty)
            im = Image.open(io.BytesIO(data)).convert('RGB')
            if im.size != (256, 256):
                im = im.resize((256, 256))
            canvas.paste(im, ((tx - tx0) * 256, (ty - ty0) * 256))
            time.sleep(0.08)
    NW, NE = lat_of_ty(ty0, z), lat_of_ty(ty1 + 1, z)
    WL, ER = lon_of_tx(tx0, z), lon_of_tx(tx1 + 1, z)
    out_w = spec['out_w']
    out_h = int(round(out_w * h_tiles * 256 / (w_tiles * 256)))
    resized = canvas.resize((out_w, out_h), Image.LANCZOS)
    q = spec['q0']
    raw = None
    while q >= 40:
        buf = io.BytesIO()
        resized.save(buf, 'JPEG', quality=q, optimize=True, progressive=True)
        if buf.tell() <= spec['max_bytes']:
            raw = buf.getvalue()
            break
        q -= 4
    if raw is None:
        raise RuntimeError(f"{spec['name']} cannot fit {spec['max_bytes']}B")
    out_path = os.path.join(HERE, spec['name'])
    open(out_path, 'wb').write(raw)
    x0g, y0g = gpx(NW, WL, z)
    x1g, y1g = gpx(NE, ER, z)
    return dict(
        file=spec['name'], source='Esri World Street Map', z=z,
        tiles=n_tiles, tile_range=[tx0, ty0, tx1, ty1],
        tile_grid=[w_tiles, h_tiles],
        bbox=dict(south=round(NE, 5), north=round(NW, 5), west=round(WL, 5), east=round(ER, 5)),
        width=out_w, height=out_h, jpeg_quality=q, bytes=len(raw),
        gpx0=[x0g, y0g], gpx1=[x1g, y1g],
        used_tile_url=TILE_URL,
    ), n_tiles


def main():
    try:
        from PIL import Image
    except ImportError:
        sys.exit('需要 Pillow: pip install pillow --user')
    meta = dict(
        source='Esri World Street Map',
        attribution='底图 © Esri World Street Map · 数据 © OpenStreetMap contributors',
    )
    total = 0
    for key, spec in [('city', CITY), ('region', REGION)]:
        m, n = build_one(spec, Image)
        meta[key] = m
        total += n
        print(f"{key}: {m['width']}x{m['height']} z={m['z']} tiles={n} q={m['jpeg_quality']} bytes={m['bytes']} ({m['bytes']/1024:.1f}KB)")
    meta['tiles_total'] = total
    if total > 80:
        sys.exit(f'瓦片总数 {total} > 80')
    print('tiles total:', total)
    open(os.path.join(HERE, 'map_meta.json'), 'w', encoding='utf-8').write(
        json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
