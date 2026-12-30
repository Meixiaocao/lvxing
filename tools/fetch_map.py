# -*- coding: utf-8 -*-
"""下载芒市城区真实地图瓦片并拼成一张底图（可复现）。

用法：python tools/fetch_map.py
输出：tools/map.jpg（≤350KB）、tools/map_meta.json（投影/边界/尺寸）

瓦片源：Esri World Street Map（本机 Carto/OSM 不可达时使用，带底图署名）
"""
import io, json, math, os, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JPG = os.path.join(HERE, 'map.jpg')
OUT_META = os.path.join(HERE, 'map_meta.json')
CACHE = os.path.join(HERE, '_tilecache')
UA = {'User-Agent': 'shenghuo-trip-page/1.0'}

Z = 14
# 覆盖：机场(24.400,98.531) 西南 — 法帕温泉(24.374,98.557) 南 — 广场/新玩厂(24.446) 北
# 傣族古镇(24.439,98.607) / 新玩厂(24.446,98.600) 东 — 丙午(24.433,98.569) 西
SOUTH, NORTH = 24.3710, 24.4480
WEST, EAST = 98.5075, 98.6344
OUT_W, OUT_H = 1440, 960

TILE_URLS = [
    'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
    'https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png',
    'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
]


def lonlat_to_gpx(lat, lon, z):
    """Web Mercator 全局像素坐标（原点左上，256*2^z 见方）。"""
    n = 256 * (2 ** z)
    x = (lon + 180.0) / 360.0 * n
    lat_r = math.radians(lat)
    y = (1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n
    return x, y


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def get_tile(z, x, y):
    os.makedirs(CACHE, exist_ok=True)
    cache_path = os.path.join(CACHE, f'{z}_{x}_{y}.tile')
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 200:
        return open(cache_path, 'rb').read(), None
    last = None
    for tpl in TILE_URLS:
        url = tpl.format(z=z, x=x, y=y)
        for attempt in range(2):
            try:
                data = fetch(url)
                if len(data) > 200:
                    open(cache_path, 'wb').write(data)
                    return data, tpl
                last = f'{url} -> {len(data)}B'
            except Exception as e:  # noqa
                last = f'{url} -> {e}'
                time.sleep(0.5)
    raise RuntimeError(f'tile {z}/{x}/{y} failed: {last}')


def main():
    try:
        from PIL import Image
    except ImportError:
        sys.exit('需要 Pillow: pip install pillow --user')

    x0g, y0g = lonlat_to_gpx(NORTH, WEST, Z)   # 左上
    x1g, y1g = lonlat_to_gpx(SOUTH, EAST, Z)   # 右下
    tx0, ty0 = int(math.floor(x0g / 256)), int(math.floor(y0g / 256))
    tx1, ty1 = int(math.floor(x1g / 256)), int(math.floor(y1g / 256))
    w_tiles, h_tiles = tx1 - tx0 + 1, ty1 - ty0 + 1
    total_tiles = w_tiles * h_tiles
    print(f'z={Z} tiles x[{tx0}..{tx1}] y[{ty0}..{ty1}] = {w_tiles}x{h_tiles} = {total_tiles} 张')
    if total_tiles > 30:
        sys.exit(f'瓦片数 {total_tiles} > 30，请缩小范围或降 z')

    canvas = Image.new('RGB', (w_tiles * 256, h_tiles * 256), (245, 242, 236))
    used_tpl = None
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            data, tpl = get_tile(Z, tx, ty)
            if tpl:
                used_tpl = tpl
            im = Image.open(io.BytesIO(data)).convert('RGB')
            if im.size != (256, 256):
                im = im.resize((256, 256))
            canvas.paste(im, ((tx - tx0) * 256, (ty - ty0) * 256))
            print('  tile', tx, ty, len(data))
            time.sleep(0.12)

    # 裁到精确 bbox（原生像素），再缩放至 OUT_W x OUT_H
    left = x0g - tx0 * 256
    top = y0g - ty0 * 256
    right = x1g - tx0 * 256
    bottom = y1g - ty0 * 256
    crop = canvas.crop((int(round(left)), int(round(top)), int(round(right)), int(round(bottom))))
    resized = crop.resize((OUT_W, OUT_H), Image.LANCZOS)

    # 压到 ≤350KB
    quality = 82
    while quality >= 50:
        buf = io.BytesIO()
        resized.save(buf, 'JPEG', quality=quality, optimize=True, progressive=True)
        if buf.tell() <= 350 * 1024:
            break
        quality -= 4
    raw = buf.getvalue()
    open(OUT_JPG, 'wb').write(raw)
    meta = {
        'source': 'Esri World Street Map',
        'attribution': '底图 © Esri World Street Map · 地图数据 © OpenStreetMap contributors',
        'z': Z,
        'tiles': total_tiles,
        'tile_range': [tx0, ty0, tx1, ty1],
        'bbox': {'south': SOUTH, 'north': NORTH, 'west': WEST, 'east': EAST},
        'width': OUT_W,
        'height': OUT_H,
        'jpeg_quality': quality,
        'bytes': len(raw),
        'gpx0': [x0g, y0g],
        'gpx1': [x1g, y1g],
        'used_tile_url': used_tpl or TILE_URLS[0],
    }
    open(OUT_META, 'w', encoding='utf-8').write(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f'map.jpg {OUT_W}x{OUT_H} q={quality} bytes={len(raw)} ({len(raw)/1024:.1f}KB)')


if __name__ == '__main__':
    main()
