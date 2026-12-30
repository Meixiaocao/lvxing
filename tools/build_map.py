# -*- coding: utf-8 -*-
"""把 tools/map.jpg（真实底图）与行程节点/线路/里程叠成内联 SVG，注入 index.html。

用法：python tools/fetch_map.py && python tools/build_map.py
"""
import base64, json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
INDEX = os.path.join(SITE, 'index.html')
META = json.load(open(os.path.join(HERE, 'map_meta.json'), encoding='utf-8'))
W, H = META['width'], META['height']
GX0, GY0 = META['gpx0']
GX1, GY1 = META['gpx1']

C_GOLD = '#D48A3B'
C_GREEN = '#1F4E3D'
C_TEAL = '#2F8F83'
C_PURPLE = '#7A5C9E'
C_BLUE = '#3C6E9F'
C_TEXT = '#2A2723'
C_MUTED = '#6E675C'

FONT = "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"
NAME_FS = 25
TIME_FS = 24
MILE_FS = 23


def gpx(lat, lon, z=14):
    n = 256 * (2 ** z)
    x = (lon + 180.0) / 360.0 * n
    r = math.radians(lat)
    y = (1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0 * n
    return x, y


def to_px(lat, lon):
    x, y = gpx(lat, lon)
    return ((x - GX0) / (GX1 - GX0) * W, (y - GY0) / (GY1 - GY0) * H)


def hav(a, b):
    R = 6371.0
    la1, lo1 = map(math.radians, a)
    la2, lo2 = map(math.radians, b)
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


# 坐标（OSM Overpass / Photon，24.4N 98.58E 一带）
COORD = {
    'airport': (24.39982, 98.53113),   # 德宏芒市国际机场（OSM way/141056295）
    'stay': (24.4400, 98.5850),        # 住处（4 家候选均在市区，近似取市中心）
    'lunch1': (24.4310, 98.5890),      # 午饭·傣味（市区，近似）
    'tree': (24.43844, 98.58421),      # 树包塔 = 铁城佛塔（Photon/OSM）
    'bodhi': (24.4380, 98.5877),       # 菩提街（OSM way/469220826，阿喝咖啡在街上）
    'silver': (24.42072, 98.59466),    # 勐焕银塔（OSM way/660705543）
    'gold': (24.42652, 98.59593),      # 勐焕大金塔（OSM way/660705530）
    'dinner': (24.4308, 98.5918),      # 晚饭·孔雀宴（近勐巴娜西美食城，近似）
    'xwc': (24.44621, 98.60031),       # 新玩厂夜市（OSM way/971287657）
    'lang': (24.4299, 98.5730),        # 浪浪家·洗头 人保路店（人保路，近似）
    'zao': (24.4430, 98.5815),         # 烂路早点（市区，近似）
    'market': (24.4333, 98.5766),      # 丙午街集市（丙午路，近似）
    'lunch2': (24.4324, 98.5692),      # 午饭·傣家小院（丙午村，近似）
    'zhen': (24.42944, 98.58770),      # 勐巴娜西珍奇园（OSM way/513929245）
    'book': (24.42468, 98.59598),      # 雷牙让书店（OSM node）
    'square': (24.44400, 98.57750),    # 芒市广场（OSM way/1012558562）
    'peacock': (24.41218, 98.60061),   # 孔雀湖（芒究水库，OSM way/660705521）
    'fapa': (24.37395, 98.55716),      # 法帕芒蚌温泉度假村（OSM way/971299795）
    'daizu': (24.4385, 98.6075),       # 傣族古镇（OSM way 群中心）
}
P = {k: to_px(*v) for k, v in COORD.items()}


def text_w(s, fs):
    w = 0.0
    for ch in s:
        if ord(ch) > 255:
            w += 1.0 * fs
        elif ch in '·.,:;()（） ':
            w += 0.5 * fs
        else:
            w += 0.58 * fs
    return w


# ---------- 节点标签（手工排布：左右两栏 + 机场 / 法帕 / 孔雀湖 / 傣族古镇） ----------
NODE_LABELS = [
    # 左栏（text-anchor:end，右边缘 x=440）
    dict(key='square', lines=[('芒市广场', C_TEXT, NAME_FS), ('19:30 打跳', C_GREEN, TIME_FS)], anchor='end', x=440, y=24, dots=['square']),
    dict(key='zao', lines=[('烂路早点', C_TEXT, NAME_FS), ('08:30', C_GREEN, TIME_FS)], anchor='end', x=440, y=88, dots=['zao']),
    dict(key='stay', lines=[('住处（放行李）', C_TEXT, NAME_FS), ('12:50 · 午休 14:00', C_GOLD, TIME_FS)], anchor='end', x=440, y=152, dots=['stay']),
    dict(key='tree', lines=[('树包塔·菩提街', C_TEXT, NAME_FS), ('14:30 · 电驴约 10 分钟', C_GOLD, TIME_FS)], anchor='end', x=440, y=216, dots=['tree', 'bodhi']),
    dict(key='market', lines=[('丙午街集市', C_TEXT, NAME_FS), ('10:00', C_GREEN, TIME_FS)], anchor='end', x=440, y=280, dots=['market']),
    dict(key='lunch2', lines=[('午饭·傣家小院', C_TEXT, NAME_FS), ('12:00', C_GREEN, TIME_FS)], anchor='end', x=440, y=344, dots=['lunch2']),
    dict(key='lang', lines=[('浪浪家·洗头', C_TEXT, NAME_FS), ('21:30', C_GOLD, TIME_FS)], anchor='end', x=440, y=408, dots=['lang']),
    # 右栏（text-anchor:start，左边缘 x=1050）
    dict(key='xwc', lines=[('新玩厂夜市', C_TEXT, NAME_FS), ('20:30', C_GOLD, TIME_FS)], anchor='start', x=1080, y=32, dots=['xwc'], noleader=True),
    dict(key='lunch1', lines=[('午饭·傣味', C_TEXT, NAME_FS), ('13:15', C_GOLD, TIME_FS)], anchor='start', x=1090, y=158, dots=['lunch1']),
    dict(key='dinner', lines=[('晚饭·孔雀宴', C_TEXT, NAME_FS), ('19:00', C_GOLD, TIME_FS)], anchor='start', x=1090, y=222, dots=['dinner']),
    dict(key='zhen', lines=[('勐巴娜西珍奇园', C_TEXT, NAME_FS), ('15:30 入园', C_GREEN, TIME_FS)], anchor='start', x=1090, y=286, dots=['zhen']),
    dict(key='gold', lines=[('勐焕大金塔', C_TEXT, NAME_FS), ('18:00 外圈', C_GOLD, TIME_FS)], anchor='start', x=1090, y=350, dots=['gold']),
    dict(key='book', lines=[('雷牙让书店', C_TEXT, NAME_FS), ('17:00 日落', C_GREEN, TIME_FS)], anchor='start', x=1090, y=414, dots=['book']),
    dict(key='silver', lines=[('勐焕银塔', C_TEXT, NAME_FS), ('16:15 进 · 日落', C_GOLD, TIME_FS)], anchor='start', x=1090, y=478, dots=['silver']),
    # 孔雀湖（点左下方，避开右侧 C 线）
    dict(key='peacock', lines=[('孔雀湖 · 9 km 环湖', C_TEXT, NAME_FS), ('Day 3 A · 上午', C_TEAL, TIME_FS)], anchor='end', x=1010, y=564, dots=['peacock']),
    # 机场 / 法帕（下方）
    dict(key='airport', lines=[('德宏芒市机场', C_TEXT, NAME_FS), ('12:10 落地', C_GOLD, TIME_FS)], anchor='middle', x=268, y=660, dots=['airport']),
    dict(key='fapa', lines=[('法帕温泉 · 芒蚌明泉', C_TEXT, NAME_FS), ('市区→法帕 7.9 km·15 min', C_TEAL, TIME_FS)], anchor='middle', x=580, y=872, dots=['fapa']),
    # 傣族古镇（无时刻，灰色地标）
    dict(key='daizu', lines=[('傣族古镇', C_MUTED, NAME_FS)], anchor='start', x=1158, y=100, dots=['daizu'], noleader=True),
]

# Day3 B / C 固定文案（箭头出图方向）
ST_B = (24, 888)   # 三行
ST_C_RIGHT = 1416  # anchor=end，三行 y=740,764,788
ST_C_Y = 740

obstacles = []
dot_boxes = []
for k, (x, y) in P.items():
    dot_boxes.append((x - 22, y - 22, x + 22, y + 22))

for lab in NODE_LABELS:
    wmax = max(text_w(t, fs) for t, c, fs in lab['lines'])
    y0 = lab['y'] - NAME_FS * 0.9
    y1 = lab['y'] + (TIME_FS + 4) * (len(lab['lines']) - 1) + TIME_FS * 0.4
    if lab['anchor'] == 'end':
        box = (lab['x'] - wmax - 8, y0, lab['x'] + 8, y1)
    elif lab['anchor'] == 'start':
        box = (lab['x'] - 8, y0, lab['x'] + wmax + 8, y1)
    else:
        box = (lab['x'] - wmax / 2 - 8, y0, lab['x'] + wmax / 2 + 8, y1)
    lab['box'] = box
    obstacles.append(box)
obstacles.extend(dot_boxes)
# B / C 固定文案框
obstacles.append((ST_B[0] - 6, ST_B[1] - 28, ST_B[0] + 250, ST_B[1] + 80))
obstacles.append((ST_C_RIGHT - 320, ST_C_Y - 28, ST_C_RIGHT + 6, ST_C_Y + 80))


# ---------- 路线段 ----------
D1 = [
    ('airport', 'stay', '7.1 km 直线 · 打车 17–20 分钟'),
    ('stay', 'lunch1', '1.1 km'),
    ('lunch1', 'tree', '1.0 km'),
    ('tree', 'bodhi', '0.4 km'),
    ('bodhi', 'silver', '2.0 km 直线 · 电驴约 10 分钟'),
    ('silver', 'gold', '0.7 km'),
    ('gold', 'dinner', '0.6 km'),
    ('dinner', 'xwc', '1.9 km'),
    ('xwc', 'lang', '3.3 km'),
]
D2 = [
    ('zao', 'market', '1.2 km'),
    ('market', 'lunch2', '0.8 km'),
    ('lunch2', 'stay', '1.8 km'),
    ('stay', 'zhen', '1.2 km'),
    ('zhen', 'book', '1.0 km'),
    ('book', 'square', '2.8 km'),
]
D3A = [
    ('stay', 'peacock', '3.5 km'),
    ('peacock', 'fapa', '6.1 km'),
]

# 里程标签手工定位（中心点，已避让节点/标签；自动避让作为兜底）
MILE_POS = {
    ('airport', 'stay'): (662, 275),
    ('stay', 'lunch1'): (970, 150),
    ('lunch1', 'tree'): (860, 175),
    ('tree', 'bodhi'): (905, 68),
    ('bodhi', 'silver'): (640, 355),
    ('silver', 'gold'): (945, 310),
    ('gold', 'dinner'): (1008, 185),
    ('dinner', 'xwc'): (1030, 108),
    ('xwc', 'lang'): (770, 138),
    ('zao', 'market'): (740, 100),
    ('market', 'lunch2'): (830, 230),
    ('lunch2', 'stay'): (640, 200),
    ('stay', 'zhen'): (940, 270),
    ('zhen', 'book'): (845, 312),
    ('book', 'square'): (1020, 236),
    ('stay', 'peacock'): (1005, 380),
    ('peacock', 'fapa'): (800, 660),
}

mileage_labels = []
for color, segs in [(C_GOLD, D1), (C_GREEN, D2), (C_TEAL, D3A)]:
    for a, b, txt in segs:
        x, y = MILE_POS[(a, b)]
        tw = text_w(txt, MILE_FS)
        bw, bh = tw + 18, 34
        mileage_labels.append(dict(a=a, b=b, text=txt, color=color, cx=x, cy=y,
                                   box=(x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2)))


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def path_d(keys):
    pts = [P[k] for k in keys]
    d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    for x, y in pts[1:]:
        d += f' L{x:.1f},{y:.1f}'
    return d


def render_svg():
    b64 = base64.b64encode(open(os.path.join(HERE, 'map.jpg'), 'rb').read()).decode('ascii')
    out = []
    a = out.append
    a(f'<svg class="map-svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="跨年芒市行程地图：真实底图上叠加 Day1 金色线路（机场→住处→午饭→树包塔·菩提街→银塔→大金塔→晚饭→新玩厂夜市→浪浪家）、Day2 绿色线路（烂路早点→丙午街集市→午饭→住处午休→珍奇园→雷牙让书店→芒市广场）、Day3 三条虚线（A 孔雀湖→法帕温泉、B 瑞丽方向、C 上井坎/坝么方向）与每段直线里程">')
    a('<defs>')
    for mid, col in [('arrA', C_TEAL), ('arrB', C_PURPLE), ('arrC', C_BLUE)]:
        a(f'<marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="{col}"/></marker>')
    a('</defs>')
    a(f'<image href="data:image/jpeg;base64,{b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="none"/>')

    # 普通线路（Day1 金、Day2 绿）
    d1 = path_d(['airport', 'stay', 'lunch1', 'tree', 'bodhi', 'silver', 'gold', 'dinner', 'xwc', 'lang'])
    d2 = path_d(['zao', 'market', 'lunch2', 'stay', 'zhen', 'book', 'square'])
    for d, col in [(d1, C_GOLD), (d2, C_GREEN)]:
        a(f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-opacity=".85" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>')
        a(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>')

    # Day3 A：住处→孔雀湖（弧线绕右侧）→法帕（虚线 + 箭头）
    da1 = f'M{P["stay"][0]:.1f},{P["stay"][1]:.1f} Q1150,230 {P["peacock"][0]:.1f},{P["peacock"][1]:.1f}'
    da2 = f'M{P["peacock"][0]:.1f},{P["peacock"][1]:.1f} L{P["fapa"][0]:.1f},{P["fapa"][1]:.1f}'
    for dd, mk in [(da1, ''), (da2, ' marker-end="url(#arrA)"')]:
        a(f'<path d="{dd}" fill="none" stroke="#FFFFFF" stroke-opacity=".85" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="8 6"/>')
        a(f'<path d="{dd}" fill="none" stroke="{C_TEAL}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="8 6"{mk}/>')

    # Day3 B / C 曲线出图
    for dd, col, mk in [
        ('M879.4,99.8 C 800,380 560,680 120,860', C_PURPLE, 'arrB'),
        ('M879.4,99.8 C 1000,320 1090,620 1122,946', C_BLUE, 'arrC'),
    ]:
        a(f'<path d="{dd}" fill="none" stroke="#FFFFFF" stroke-opacity=".85" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="8 6"/>')
        a(f'<path d="{dd}" fill="none" stroke="{col}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="8 6" marker-end="url(#{mk})"/>')

    # 节点圆点
    def dot(x, y, col, r=7.5):
        a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#FFFFFF" stroke="{col}" stroke-width="4.5"/>')
        a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.32:.1f}" fill="{col}"/>')

    for k in ['airport', 'stay', 'lunch1', 'tree', 'bodhi', 'silver', 'gold', 'dinner', 'xwc', 'lang']:
        dot(*P[k], C_GOLD)
    for k in ['zao', 'market', 'lunch2', 'zhen', 'book', 'square']:
        dot(*P[k], C_GREEN)
    for k in ['peacock', 'fapa']:
        dot(*P[k], C_TEAL)
    dot(*P['daizu'], '#9A8F7E', 6.5)

    # 引线（画在里程药丸下层）
    for lab in NODE_LABELS:
        if lab.get('noleader'):
            continue
        col = lab['lines'][-1][1]
        if lab['anchor'] == 'end':
            sx = lab['x'] + 6
        elif lab['anchor'] == 'start':
            sx = lab['x'] - 6
        else:
            sx = lab['x']
        sy = lab['y'] - 6
        for dk in lab['dots']:
            dx, dy = P[dk]
            a(f'<path d="M{sx:.1f},{sy:.1f} L{dx:.1f},{dy:.1f}" fill="none" stroke="{col}" stroke-opacity=".45" stroke-width="1.8"/>')

    # 里程标签（白底药丸 + 彩字）
    for m in mileage_labels:
        x, y, w, h = m['box'][0], m['box'][1], m['box'][2] - m['box'][0], m['box'][3] - m['box'][1]
        a(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="9" fill="#FFFFFF" fill-opacity=".88" stroke="{m["color"]}" stroke-opacity=".5" stroke-width="1.4"/>')
        a(f'<text x="{m["cx"]:.1f}" y="{m["cy"] + MILE_FS * 0.35:.1f}" text-anchor="middle" font-size="{MILE_FS}" font-weight="700" fill="{m["color"]}" style="font-family:{FONT}">{esc(m["text"])}</text>')

    # 节点标签文字
    for lab in NODE_LABELS:
        for i, (txt, col, fs) in enumerate(lab['lines']):
            y = lab['y'] + i * (TIME_FS + 4)
            weight = 400 if i == 0 else 700
            a(f'<text x="{lab["x"]:.1f}" y="{y:.1f}" text-anchor="{lab["anchor"]}" font-size="{fs}" font-weight="{weight}" fill="{col}" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round" paint-order="stroke" style="font-family:{FONT}">{esc(txt)}</text>')

    # Day3 B（左下角三行）
    bx, by = ST_B
    for i, (txt, ty) in enumerate([('Day 3 B · → 瑞丽', NAME_FS), ('莫里瀑布 / 一寨两国', TIME_FS), ('≈90 km · 包车 2h', TIME_FS)]):
        a(f'<text x="{bx}" y="{by + i * 26}" font-size="{ty}" font-weight="700" fill="{C_PURPLE}" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round" paint-order="stroke" style="font-family:{FONT}">{esc(txt)}</text>')
    # Day3 C（右下，右对齐）
    for i, (txt, ty) in enumerate([('Day 3 C · 近郊', NAME_FS), ('上井坎榕树王 / 坝么瀑布', TIME_FS), ('半日包车 ≈30 km', TIME_FS)]):
        a(f'<text x="{ST_C_RIGHT}" y="{ST_C_Y + i * 24}" text-anchor="end" font-size="{ty}" font-weight="700" fill="{C_BLUE}" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round" paint-order="stroke" style="font-family:{FONT}">{esc(txt)}</text>')

    a('</svg>')
    return '\n'.join(out), b64


LEGEND = '''  <div class="map-legend">
    <span><i></i>Day 1 金色实线</span>
    <span><i class="d2"></i>Day 2 绿色实线</span>
    <span><i class="a"></i>Day 3 A 温泉（青虚线）</span>
    <span><i class="b"></i>Day 3 B 瑞丽（紫虚线）</span>
    <span><i class="c"></i>Day 3 C 近郊（蓝虚线）</span>
  </div>
  <p class="small map-note">里程为点位间直线距离，实际驾车略长；部分点位为近似位置（住处、午饭、晚饭、浪浪家、烂路早点、丙午街集市）。底图 © Esri World Street Map · 地图数据 © OpenStreetMap contributors</p>'''


def build_card(svg):
    return f'''<div class="card" id="map-card">
  <h2>地图与时间线路 <span class="small">真实地图底图 · 叠加线路、时刻与直线里程</span></h2>
  <div class="map-scroll">
{svg}
  </div>
{LEGEND}
  <p class="small" style="margin:6px 0 0">点下方逐日行程看每一步细节。</p>
  <div class="map-timeline">
    <div class="map-tl"><b style="color:#B2701F">Day 1 · 1/1 周五</b>12:10 落地 → 12:50 住处放行李 → 13:15 午饭 → 14:30 租电驴·树包塔/菩提街 → 15:40 阿喝咖啡 → 16:15 银塔 → 18:00 金塔外圈 → 19:00 晚饭 → 20:30 新玩厂夜市 → 21:30 浪浪家洗头</div>
    <div class="map-tl"><b style="color:#1F4E3D">Day 2 · 1/2 周六</b>08:30 烂路早点 → 10:00 丙午街集市 → 12:00 午饭 → 14:00 住处午休 → 15:30 珍奇园 → 17:00 雷牙让书店 → 19:30 芒市广场打跳 → 21:00 烧烤/泡鲁达</div>
    <div class="map-tl"><b style="color:#2F8F83">Day 3 · 1/3 周日（三选一开关）</b>A 温泉：孔雀湖 9km 环湖 → 小宇咖啡 → 法帕芒蚌明泉（8km·15min）<br>B 瑞丽：莫里瀑布 / 一寨两国（≈90km，包车）<br>C 近郊：上井坎榕树王 / 坝么瀑布（≈30km）</div>
  </div>
</div>

'''


def main():
    svg, b64 = render_svg()
    html = open(INDEX, encoding='utf-8').read()

    old_css = re.search(r'\.map-scroll\{.*?\.maplink\{[^}]*\}', html, re.S)
    assert old_css, 'map css not found'
    new_css = '''#map-card{scroll-margin-top:58px}
.map-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch;border-radius:12px;border:1px solid #E6DDD0;background:#F4EFE6}
.map-svg{display:block;width:100%;height:auto}
@media(max-width:600px){.map-svg{min-width:680px}}
.map-legend{display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:10px;font-size:12.5px;color:var(--muted)}
.map-legend span{display:inline-flex;align-items:center;gap:6px}
.map-legend i{display:inline-block;width:26px;height:0;border-top:3px solid #D48A3B;border-radius:2px}
.map-legend i.d2{border-top-color:#1F4E3D}
.map-legend i.a{border-top:3px dashed #2F8F83}
.map-legend i.b{border-top:3px dashed #7A5C9E}
.map-legend i.c{border-top:3px dashed #3C6E9F}
.map-note{margin:6px 0 0;line-height:1.6}
.map-timeline{display:grid;grid-template-columns:1fr;gap:8px;margin-top:10px}
@media(min-width:680px){.map-timeline{grid-template-columns:1fr 1fr 1fr}}
.map-tl{border:1px solid var(--line);border-radius:10px;padding:8px 10px;background:#FFFDF9;font-size:12.5px;line-height:1.7}
.map-tl b{display:block;font-size:12.5px;margin-bottom:2px}
.maplink{display:inline-block;font-size:12.5px;font-weight:600;text-decoration:none;padding:1px 9px;border-radius:20px;background:var(--gold-soft);color:#8a5620}'''
    html = html[:old_css.start()] + new_css + html[old_css.end():]

    start = html.index('<div class="card" id="map-card">')
    end = html.index('<div class="card">\n  <h2>逐日行程</h2>')
    html = html[:start] + build_card(svg) + html[end:]

    open(INDEX, 'w', encoding='utf-8').write(html)
    print('index.html bytes:', os.path.getsize(INDEX))


if __name__ == '__main__':
    main()
