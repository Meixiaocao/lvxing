# -*- coding: utf-8 -*-
"""生成 index.html：真实底图（城区 + 区域）+ 内联 SVG 动态缩放地图 + 行程步骤时间线 + 播放控制。

用法：python tools/fetch_map.py && python tools/build_map.py
坐标全部按 map_meta.json 的 Web Mercator gpx 投影计算，可复现。
"""
import base64, json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
INDEX = os.path.join(SITE, 'index.html')
META = json.load(open(os.path.join(HERE, 'map_meta.json'), encoding='utf-8'))
CM, RM = META['city'], META['region']
CW, CH = CM['width'], CM['height']
RW, RH = RM['width'], RM['height']

C_GOLD = '#D48A3B'
C_GREEN = '#1F4E3D'
C_TEAL = '#2F8F83'
C_PURPLE = '#7A5C9E'
C_BLUE = '#3C6E9F'
C_RED = '#B84A39'
C_TEXT = '#2A2723'
C_MUTED = '#6E675C'
FONT = "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"


def gpx(lat, lon, z):
    n = 256 * (2 ** z)
    x = (lon + 180.0) / 360.0 * n
    r = math.radians(lat)
    y = (1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0 * n
    return x, y


def proj(lat, lon, m):
    x, y = gpx(lat, lon, m['z'])
    x0, y0 = m['gpx0']
    x1, y1 = m['gpx1']
    return ((x - x0) / (x1 - x0) * m['width'], (y - y0) / (y1 - y0) * m['height'])


def hav(a, b):
    R = 6371.0
    la1, lo1 = map(math.radians, a)
    la2, lo2 = map(math.radians, b)
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


# 真实坐标来自 map_meta.json["poi"]（WGS84，含 src 来源与 approx 标记）
POI = META['poi']
COORD = {k: (v['lat'], v['lon']) for k, v in POI.items()}
APPROX = [k for k, v in POI.items() if v.get('approx')]
P = {k: proj(v[0], v[1], CM) for k, v in COORD.items()}
GY = proj(26.65, 106.63, RM)           # 贵阳
MS = proj(24.39982, 98.53113, RM)      # 芒市机场
RL = proj(24.0, 97.85, RM)             # 瑞丽

# 节点中文名（地图气泡 / 可点击）
NODE_NAME = {
    'airport': '德宏芒市机场', 'stay': '住处·听黛山', 'lunch1': '午饭 · 曼泰（梵诗酒店）', 'tree': '树包塔',
    'bodhi': '菩提街 · 阿喝咖啡', 'silver': '勐焕银塔', 'gold': '大金塔外圈', 'dinner': '晚饭 · 孔雀宴',
    'xwc': '新玩厂夜市', 'lang': '浪浪家洗头', 'zao': '烂路早点', 'market': '丙午街集市',
    'lunch2': '午饭 · 傣家小院', 'book': '雷牙让书店', 'square': '芒市广场',
    'peacock': '孔雀湖', 'xiaoyu': '来回咖啡 · 孔雀湖', 'fapa': '法帕芒蚌明泉', 'daizu': '傣族古镇',
}

# ---------- 线路段 ----------
# (id, a, b, 里程文案, 颜色, 虚实, 所属 day, branch, 主步骤)
SEGS = [
    # Day 1 · 以住处听黛山为圆心（机场→住处→午饭→入住/拍照→孔雀湖→银塔→金塔→市区晚饭→夜市→洗头→回住处）
    ('s-air-stay', 'airport', 'stay', '8.1 km', C_GOLD, 'solid', 'd1', '', 'd1-land'),
    ('s-stay-lunch1', 'stay', 'lunch1', '1.7 km', C_GOLD, 'solid', 'd1', '', 'd1-lunch'),
    ('s-stay-peacock', 'stay', 'peacock', '0.5 km', C_GOLD, 'solid', 'd1', '', 'd1-peacock'),
    ('s-peacock-silver', 'peacock', 'silver', '1.5 km', C_GOLD, 'solid', 'd1', '', 'd1-silver'),
    ('s-silver-gold', 'silver', 'gold', '0.5 km', C_GOLD, 'solid', 'd1', '', 'd1-gold'),
    ('s-gold-dinner', 'gold', 'dinner', '2.7 km', C_GOLD, 'solid', 'd1', '', 'd1-dinner'),
    ('s-dinner-xwc', 'dinner', 'xwc', '3.0 km', C_GOLD, 'solid', 'd1', '', 'd1-xwc'),
    ('s-xwc-lang', 'xwc', 'lang', '4.0 km', C_GOLD, 'solid', 'd1', '', 'd1-lang'),
    ('s-lang-stay', 'lang', 'stay', '4.2 km', C_GOLD, 'solid', 'd1', '', 'd1-back'),
    # Day 2 · 上午进城（顺路树包塔/菩提街→丙午街）→ 回东边退房 → 午饭/定房/午休 → 傍晚书店 → 广场
    ('s-stay-tree', 'stay', 'tree', '2.9 km', C_GREEN, 'solid', 'd2', '', 'd2-tree'),
    ('s-tree-bodhi', 'tree', 'bodhi', '0.4 km', C_GREEN, 'solid', 'd2', '', 'd2-tree'),
    ('s-bodhi-market', 'bodhi', 'market', '1.3 km', C_GREEN, 'solid', 'd2', '', 'd2-market'),
    ('s-market-stay', 'market', 'stay', '3.2 km', C_GREEN, 'solid', 'd2', '', 'd2-checkout'),
    ('s-stay-lunch2', 'stay', 'lunch2', '3.8 km', C_GREEN, 'solid', 'd2', '', 'd2-lunch'),
    ('s-stay-book', 'stay', 'book', '1.2 km', C_GREEN, 'solid', 'd2', '', 'd2-book'),
    ('s-book-square', 'book', 'square', '2.9 km', C_GREEN, 'solid', 'd2', '', 'd2-square'),
    ('s-square-stay', 'square', 'stay', '3.8 km', C_GREEN, 'solid', 'd2', '', 'd2-back'),
    # Day 3 A · 温泉躺平（住处→法帕→住处→孔雀湖/来回咖啡）
    ('s-stay-fapa', 'stay', 'fapa', '7.5 km', C_TEAL, 'dash', 'd3a', 'only-a', 'd3a-fapa'),
    ('s-peacock-xiaoyu', 'peacock', 'xiaoyu', '1.1 km', C_TEAL, 'dash', 'd3a', 'only-a', 'd3a-lake'),
    # Day 3 C · 近郊
    ('s-stay-cfapa', 'stay', 'fapa', '7.5 km', C_BLUE, 'dash', 'd3c', 'only-c', 'd3c-fapa'),
    # Day 4 · 回程早晨（住处→烂路早点）
    ('s-stay-zao', 'stay', 'zao', '2.5 km', C_GOLD, 'solid', 'd4', '', 'd4-breakfast'),
]
SEG_BY_ID = {s[0]: s for s in SEGS}
SEG_BY_PAIR = {(s[1], s[2]): s[0] for s in SEGS}
# 与旧版一致的里程数值校验（直线距离，四舍五入 0.1km）
for sid, a, b, txt, *_ in SEGS:
    d = hav(COORD[a], COORD[b])
    assert abs(float(txt.split()[0]) - round(d, 1)) <= 0.11, (sid, txt, round(d, 1))
# C 线出图箭头（上井坎 / 坝么 ≈30 km）
C_ARROW = 'M{:.1f},{:.1f} C {:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f}'.format(
    P['stay'][0], P['stay'][1],
    P['stay'][0] + 120, P['stay'][1] + 190,
    P['stay'][0] + 260, P['stay'][1] + 330,
    1150, 985)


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


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


# ---------- 里程标签自动避让 ----------
def seg_rect_cross(x1, y1, x2, y2, box):
    xmin, ymin, xmax, ymax = box
    dx, dy = x2 - x1, y2 - y1
    p = (-dx, dx, -dy, dy)
    q = (x1 - xmin, xmax - x1, y1 - ymin, ymax - y1)
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if abs(pi) < 1e-9:
            if qi < 0:
                return False
        else:
            t = qi / pi
            if pi < 0:
                if t > u2:
                    return False
                if t > u1:
                    u1 = t
            else:
                if t < u1:
                    return False
                if t < u2:
                    u2 = t
    return u1 <= u2


MILE_FS = 9.5
placed_boxes = []
node_boxes = [(P[k][0] - 12, P[k][1] - 12, P[k][0] + 12, P[k][1] + 12) for k in P]
# 傣族古镇地标文字与 C 线出图说明也作为障碍物
node_boxes.append((P['daizu'][0] + 6, P['daizu'][1] - 8, P['daizu'][0] + 56, P['daizu'][1] + 8))
node_boxes.append((960, 982, 1002, 1022))
seg_lines = [(P[a][0], P[a][1], P[b][0], P[b][1]) for sid, a, b, *_ in SEGS]
mile_labels = []
for sid, a, b, txt, col, style, day, br, step in SEGS:
    x1, y1 = P[a]
    x2, y2 = P[b]
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    tx, ty = dx / L, dy / L
    tw = text_w(txt, MILE_FS)
    bw, bh = tw + 8, 15
    best = None
    for gap in (14, -14, 26, -26, 38, -38, 50, -50, 64, -64, 78, -78, 92, -92, 108, -108):
        for slide in (0, 24, -24, 48, -48, 70, -70):
            cx, cy = mx + nx * gap + tx * slide, my + ny * gap + ty * slide
            box = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
            if box[0] < 2 or box[2] > CW - 2 or box[1] < 2 or box[3] > CH - 2:
                pen = 2000
            else:
                pen = 0
            for ob in placed_boxes + node_boxes:
                ox = max(0, min(box[2], ob[2]) - max(box[0], ob[0]))
                oy = max(0, min(box[3], ob[3]) - max(box[1], ob[1]))
                pen += ox * oy * 4
            for lx1, ly1, lx2, ly2 in seg_lines:
                if seg_rect_cross(lx1, ly1, lx2, ly2, box):
                    pen += 900
            if best is None or pen < best[0]:
                best = (pen, cx, cy, box)
    _, cx, cy, box = best
    placed_boxes.append(box)
    mile_labels.append(dict(sid=sid, txt=txt, color=col, cx=cx, cy=cy, box=box, day=day, br=br, step=step))


def seg_path(sid):
    if sid == 'c-arrow':
        return C_ARROW
    s = SEG_BY_ID[sid]
    x1, y1 = P[s[1]]
    x2, y2 = P[s[2]]
    return 'M{:.1f},{:.1f} L{:.1f},{:.1f}'.format(x1, y1, x2, y2)


# ---------- 行程步骤 ----------
# 字段：id, time, day, branch, layer, title, desc, meta, nodes(全部高亮), node(主节点/气泡), segs, todo, flight, dur
BRANCH_NAME = {'A': 'A 温泉', 'B': 'B 瑞丽', 'C': 'C 近郊'}
STEPS = [
    # Day 1
    dict(id='d1-home', time='08:05', day='d1', branch='', layer='region',
         title='贵阳出发 · 家 → 机场',
         desc='08:05–08:15 出门，地铁约 50 分钟到贵阳 T2；<b>09:50 值机截载</b>，别卡点。',
         meta='地铁约 50 分钟 · 09:50 截载', meta_short='地铁约 50 分钟', dur=2600),
    dict(id='d1-fly', time='10:20', day='d1', branch='', layer='region', flight='out',
         title='DR5325 起飞 → 12:10 落地芒市',
         desc='1/1 10:20 贵阳 T2 起飞 → 12:10 德宏芒市；2 人 ¥1031 已出票，15kg 托运/人、<b>无餐食</b>（落地先吃午饭）。',
         meta='1/1 10:20 DR5325 起飞 → 12:10 落地 · 已出票 ¥1031', meta_short='1h50m · 已出票', dur=3300),
    dict(id='d1-land', time='12:10', day='d1', branch='', layer='city',
         title='落地芒市 · 免费接机去听黛山',
         desc='德宏芒市机场 → 听黛山 8.1 km 直线（车程约 10.2 km，20–25 分钟）。<b>民宿免费接机</b>（专车，需提前至少 1 天联系酒店预约；住客评价：入住前酒店会记录航班信息、安排接机）；没约到就打车 20–25 分钟，12:50 前到。',
         meta='8.1 km 直线 · 免费接机（提前 1 天约）/ 打车 20–25 分钟', meta_short='8.1 km · 接机 20–25 分钟',
         nodes=['airport', 'stay'], node='airport', segs=['s-air-stay']),
    dict(id='d1-stay', time='12:50', day='d1', branch='', layer='city',
         title='到住处 · 听黛山（先放行李）', tag='已订 ¥217 含双早', tag_cls='ok-tag',
         desc='1/1 晚已订：<b>听黛山•傣式木楼美宿（勐焕大金塔•芒晃村景区店）</b>，黍离·大床｜对花窗（35–38㎡ 二层，1.8m 大床，傣家景 + 零压记忆枕 + 客房冰箱）；浴室：浴缸或淋浴、浴袍、化妆放大镜、24h 热水、吹风机、拖鞋。14:00 后入住，<b>含 1/2 双早 2 份</b>（餐厅 08:00–10:00，傣族大姐现煮米线/饵丝）；¥217 已付；1/1 18:00 前免费取消、之后扣 ¥108.5；<b>1/2 12:00 前退房</b>。位置：芒市镇松树寨村民委员会芒晃村73号（松树寨村民委员会芒晃村73号；600 多年傣族古村，金塔银塔脚下，孔雀湖 0.5 km）。12:50 先寄存行李（免费寄存），14:00 再进房。1/2、1/3 两晚到芒市再看。',
         meta='1/1 已订 ¥217 已付 含双早 · 1/2 12:00 前退房 · 1/2–1/3 到芒市再看',
         meta_attr='1/1 已订 ¥217 已付 含双早 · 1/2 12:00 前退房', meta_short='1/1 已订 ¥217 含双早',
         nodes=['stay'], node='stay', segs=[]),
    dict(id='d1-lunch', time='13:15', day='d1', branch='', layer='city',
         title='午饭 · 第一顿热乎的',
         desc='机上无餐，先吃饱：曼泰餐厅（梵诗酒店一楼，傣族古镇一期；缅甸/东南亚菜，人均 ¥80–100）、小瓦碴厨房（¥85）或爱华手抓饭（¥45）。住处→曼泰 1.7 km 直线，打车 5 分钟（起步价）/ 步行约 20 分钟；电驴 14:30 再租。',
         meta='住处→午饭 1.7 km 直线 · 打车 5 分钟', meta_short='1.7 km · 打车 5 分钟',
         nodes=['stay', 'lunch1'], node='lunch1', segs=['s-stay-lunch1']),
    dict(id='d1-checkin', time='14:15', day='d1', branch='', layer='city',
         title='办入住 · 听黛山的木楼与花窗',
         desc='回住处办入住（14:00 后）。亮点：2023 年开业的两层<b>傣式木楼 + 中式庭院</b>，绿意盎然、院子舒服；一楼公区大（茶台免费泡各种茶、咖啡厅/酒吧）；二楼电动摇椅；<b>携程标签「拍照出片」</b>，4.8 分 367 条（卫生 4.9；环境优雅 104 / 提供接送 50 / 早餐很棒 44 / 有设计感 27）。免费接送机、管家服务、免费停车/行李寄存。',
         meta='已含双早 2 份 · 免费茶台/管家 · 4.8 分 367 条',
         meta_attr='已含双早 · 免费茶台 · 4.8 分 367 条', meta_short='办入住 · 木楼/花窗',
         nodes=['stay'], node='stay', segs=[]),
    dict(id='d1-ebike', time='14:30', day='d1', branch='', layer='city',
         title='租电驴 · 云游畅骑',
         desc='两人各租 1 辆：¥24.9–33/天、¥48/2 天，免费换电、任意门店还车；广场 / 丙午街 / 傣族古镇都有店，芒晃村村口也有一家（住客分享从村里走过去 7–8 分钟）；客栈自己也出租小电驴（住客评价「可以租客栈的小电驴，满城跑」）。',
         meta='约 ¥25–33/辆/天 · 两人各 1 辆', meta_short='¥24.9–33/天',
         nodes=['stay'], node='stay', segs=[]),
    dict(id='d1-photo', time='14:50', day='d1', branch='', layer='city',
         title='住处拍照 · 木楼 / 花窗 / 庭院',
         desc='14:50–15:40 暖光：<b>对花窗</b>（二层房内，窗棂作前景框 + 窗外傣家屋脊/远山；侧光拍窗边人像，逆光拍窗棂剪影）→ 一楼庭院/走廊 → 木楼外观（仰拍两层傣式木楼 + 屋檐绿植）。<b>「只拍 3 张」</b>：① 对花窗框景人像（XF35 F2 光圈 2.8）② 木楼外观 + 庭院人站走廊 ③ 次日 08:00 前村巷晨光（或夜里浴缸暖灯）。其它时段：08:00 前村巷人少，09:30 后村里拍照游客多。',
         meta='拍照时段：08:00 前晨光 / 14:30–16:00 花窗 / 夜里浴缸 · 只拍 3 张见下卡',
         meta_attr='木楼/花窗/庭院 · 只拍 3 张', meta_short='木楼 · 花窗 · 只拍 3 张',
         nodes=['stay'], node='stay', segs=[]),
    dict(id='d1-peacock', time='15:45', day='d1', branch='', layer='city',
         title='孔雀湖 · 步行可达',
         desc='住处→孔雀湖 0.5 km 直线，步行约 7 分钟（电驴 2 分钟）；湖边栈道走 25–30 分钟，下午光柔。想坐咖啡：来回咖啡·孔雀湖在湖西侧（1.1 km 直线，步行约 15 分钟，可选）；9 km 环湖留给 Day 3 体力富余时。',
         meta='住处→孔雀湖 0.5 km 直线 · 步行 7 分钟', meta_short='0.5 km · 步行 7 分钟',
         nodes=['stay', 'peacock'], node='peacock', segs=['s-stay-peacock']),
    dict(id='d1-silver', time='16:15', day='d1', branch='', layer='city',
         title='勐焕银塔 · 日落 + 亮灯',
         desc='¥38 起，16:15 进园；天空之镜机位，浅色穿搭；山顶风大加外套。一次看日落 + 亮灯。孔雀湖→银塔 1.5 km 直线，电驴 8 分钟（从住处直接来 1.4 km）。',
         meta='孔雀湖→银塔 1.5 km 直线 · 电驴 8 分钟', meta_short='1.5 km · 电驴 8 分钟',
         nodes=['peacock', 'silver'], node='silver', segs=['s-peacock-silver']),
    dict(id='d1-gold', time='18:00', day='d1', branch='', layer='city',
         title='大金塔外圈',
         desc='不进塔，外圈看远景（免票）；风口不录口播。银塔→金塔 0.5 km 直线。',
         meta='银塔→金塔 0.5 km 直线', meta_short='0.5 km',
         nodes=['silver', 'gold'], node='gold', segs=['s-silver-gold']),
    dict(id='d1-dinner', time='19:00', day='d1', branch='', layer='city',
         title='晚饭 · 孔雀宴',
         desc='品德宏·孔雀宴（¥62）或 梦幻德宏（¥51）；排队 &gt;30 分钟立刻换 勐焕傣家 / 圣亚庄园。金塔→晚饭 2.7 km 直线，打车 8–10 分钟。',
         meta='金塔→晚饭 2.7 km 直线', meta_short='2.7 km',
         nodes=['gold', 'dinner'], node='dinner', segs=['s-gold-dinner']),
    dict(id='d1-xwc', time='20:30', day='d1', branch='', layer='city',
         title='新玩厂夜市',
         desc='轻逛：1 元串 / 甩粑粑 / 泡鲁达。',
         meta='晚饭→夜市 3.0 km 直线', meta_short='3.0 km',
         nodes=['dinner', 'xwc'], node='xwc', segs=['s-dinner-xwc']),
    dict(id='d1-lang', time='21:30', day='d1', branch='', layer='city',
         title='浪浪家缅式洗头',
         desc='人保路店营业到 24:00，21:30 时段；人均 ¥73–99，<b>务必提前预约</b>；80 分钟团购 ¥92–111。',
         meta='夜市→浪浪家 4.0 km 直线 · 打车', meta_short='4.0 km · 打车',
         nodes=['xwc', 'lang'], node='lang', segs=['s-xwc-lang']),
    dict(id='d1-back', time='22:30', day='d1', branch='', layer='city',
         title='回住处 · 听黛山',
         desc='洗完直接回住处休息，第一天收工。浪浪家→住处 4.2 km 直线，打车 10–12 分钟。',
         meta='浪浪家→住处 4.2 km 直线 · 打车 10–12 分钟', meta_short='4.2 km',
         nodes=['lang', 'stay'], node='stay', segs=['s-lang-stay']),

    # Day 2
    dict(id='d2-breakfast', time='08:00', day='d2', branch='', layer='city',
         title='听黛山双早（已含）',
         desc='已含 1/2 双早 2 份：餐厅 08:00–10:00（中式自助；单买 ¥38/人；住客评价：傣族大姐现煮米线/饵丝不输外面）。吃饱再出门；想吃烂路早点（¥15，12 点售罄）就 07:45 先去分一碗，或留到 1/4 早上去补。',
         meta='已含双早 2 份 · 08:00–10:00', meta_short='已含双早',
         nodes=['stay'], node='stay', segs=[]),
    dict(id='d2-tree', time='09:00', day='d2', branch='', layer='city',
         title='顺路可选 · 树包塔 + 菩提街', tag='顺路可选', tag_cls='opt-tag',
         desc='起得来就加：08:45 住处出发 → 树包塔（免费，5 分钟）2.9 km → 菩提街棕榈大道 + 还来小吃店黄墙红字 0.4 km（阿喝咖啡在菩提街上，可顺路坐）→ 10:00 接丙午街早市（菩提街→早市 1.3 km）。比直接去早市多 1.4 km、约 25 分钟；起不来就跳过，直接 住处→早市 3.2 km。',
         meta='住处→树包塔 2.9 km · 树包塔→菩提街 0.4 km · 顺路可选', meta_short='2.9 + 0.4 km',
         nodes=['stay', 'tree', 'bodhi'], node='tree', segs=['s-stay-tree', 's-tree-bodhi']),
    dict(id='d2-market', time='10:00', day='d2', branch='', layer='city',
         title='丙午街集市',
         desc='上午集市（导航丙午路与德瑞路交叉口，8–11 点最热闹），12 点后收摊；手作豆荚、当季草莓蓝莓，顺路 云边裂织 / 载勐商店。菩提街→集市 1.3 km 直线（住处直达 3.2 km）。',
         meta='菩提街→集市 1.3 km 直线（住处直达 3.2 km）', meta_short='1.3 km',
         nodes=['bodhi', 'market'], node='market', segs=['s-bodhi-market']),
    dict(id='d2-checkout', time='11:15', day='d2', branch='', layer='city',
         title='回住处退房（1/2 12:00 前）', tag='12:00 前退房', tag_cls='opt-tag',
         desc='集市→住处 3.2 km 直线，电驴 10 分钟 / 打车 7 分钟。<b>听黛山 1/2 12:00 前退房</b>（比常见 14:00 早 2 小时，别拖）；收好行李，前台免费寄存或直接搬去 1/2 晚住处。1/1 18:00 前免费取消已过，现在退订会扣 ¥108.5。',
         meta='集市→住处 3.2 km 直线 · 12:00 前退房', meta_short='3.2 km · 12:00 前退房',
         nodes=['market', 'stay'], node='stay', segs=['s-market-stay']),
    dict(id='d2-lunch', time='12:15', day='d2', branch='', layer='city',
         title='午饭 · 傣家小院',
         desc='丙门村傣家小院（住处→午饭 3.8 km 直线，电驴 12 分钟 / 打车 8 分钟）或 兰英锅贴（农垦路）。',
         meta='住处→午饭 3.8 km 直线', meta_short='3.8 km',
         nodes=['stay', 'lunch2'], node='lunch2', segs=['s-stay-lunch2']),
    dict(id='d2-stay', time='13:30', day='d2', branch='', layer='city', todo=True,
         title='定 1/2、1/3 两晚住宿', tag='待定',
         desc='1/2、1/3 两晚到芒市再看（1/2 当天看房再订）：续住听黛山按当天价（1/1 是 ¥217 含双早）/ 一枕云 ¥168 / 柒柒小筑 ¥216 / 梵溪花园 ¥260 双早 / PERO品睿 ¥322 / 篱笆宿 ¥395 / 云起私汤 ¥410 双早 / 屿上 ¥514 双早 / 全季 ¥652（12/30 20:10 单晚实查，详表第 2 页）。换店优先挑离早市/广场近的，或继续住东边图清静。',
         meta='待定 · 1/2 当天看房再订 · 预算见第 2 页「预算与准备」',
         meta_attr='待定 · 1/2 当天看房再订', meta_short='待定 · 到芒市再看',
         nodes=['stay'], node='', segs=[]),
    dict(id='d2-nap', time='14:15', day='d2', branch='', layer='city',
         title='午休 · 住处',
         desc='午休回血；若续住听黛山，15:30–16:30 补拍午后花窗/庭院；若换店，就近休息，16:30 出发去书店。',
         meta='午休约 2 小时 · 16:30 出发去书店', meta_short='午休',
         nodes=['stay'], node='stay', segs=[]),
    dict(id='d2-book', time='17:00', day='d2', branch='', layer='city',
         title='雷牙让书店 · 看日落',
         desc='半山看日落、俯瞰全城，互写 2027 年底明信片；室内外都能坐。住处→书店 1.2 km 直线，电驴 5 分钟 / 步行 18 分钟；17:00 前到占位。',
         meta='住处→书店 1.2 km 直线 · 电驴 5 分钟', meta_short='1.2 km · 电驴 5 分钟',
         nodes=['stay', 'book'], node='book', segs=['s-stay-book']),
    dict(id='d2-square', time='19:30', day='d2', branch='', layer='city',
         title='芒市广场打跳',
         desc='书店→广场 2.9 km 直线（电驴 10 分钟 / 打车 7 分钟）；广场跟着本地人打跳，旁边解决晚饭（品德宏·孔雀宴 0.7 km / 梦幻德宏）。',
         meta='书店→广场 2.9 km 直线', meta_short='2.9 km',
         nodes=['book', 'square'], node='square', segs=['s-book-square']),
    dict(id='d2-bbq', time='21:00', day='d2', branch='', layer='city',
         title='烧烤 / 泡鲁达盲测',
         desc='乔岩保应烧烤 ¥56 或 勐焕老奶冷饮店泡鲁达 ¥15（偏甜可说少糖）。',
         meta='广场附近', meta_short='广场附近',
         nodes=['square'], node='square', segs=[]),
    dict(id='d2-switch', time='21:00', day='d2', branch='', layer='city', todo=True,
         title='拍板 1/3 开关', tag='待定',
         desc='按体感三选一：A 温泉 / B 瑞丽包车 / C 近郊；选 B 立刻约次日包车（¥350–400/天，提前 1–2 天锁车，08:00 到住处接）。',
         meta='待定 · 1/2 晚 21:00 拍板', meta_short='待定',
         nodes=['square'], node='square', segs=[]),
    dict(id='d2-back', time='22:00', day='d2', branch='', layer='city',
         title='回住处',
         desc='广场→住处 3.8 km 直线，打车 10 分钟 / 电驴 12 分钟；第二天睡到自然醒。',
         meta='广场→住处 3.8 km 直线 · 打车 10 分钟', meta_short='3.8 km',
         nodes=['square', 'stay'], node='stay', segs=['s-square-stay']),

    # Day 3 · A（温泉躺平）
    dict(id='d3a-fapa', time='10:00', day='d3', branch='A', layer='city',
         title='法帕芒蚌明泉 · 上午场',
         desc='睡到自然醒吃完早饭出发：住处→法帕 7.5 km 直线，打车 15–20 分钟（¥20–35）；门票 ¥68 + 押金 ¥20；加 ¥198/间 开私汤包间（2 大 2 小限 3 小时）；<b>必须自带泳衣泳帽</b>；上午人少，13:30 前回。',
         meta='住处→法帕 7.5 km 直线 · 打车 15–20 分钟', meta_short='7.5 km · 打车 15–20 分钟',
         nodes=['stay', 'fapa'], node='fapa', segs=['s-stay-fapa']),
    dict(id='d3a-back', time='13:30', day='d3', branch='A', layer='city',
         title='回住处 · 午饭',
         desc='法帕→住处 7.5 km 直线，打车 15–20 分钟（晚上回程不好打车，建议下午就回，或让店家帮叫车）；村口/住处附近吃午饭，下午回住处午休。',
         meta='法帕→住处 7.5 km 直线 · 打车 15–20 分钟', meta_short='7.5 km · 打车 15–20 分钟',
         nodes=['fapa', 'stay'], node='stay', segs=[]),
    dict(id='d3a-lake', time='16:30', day='d3', branch='A', layer='city',
         title='孔雀湖 + 来回咖啡 · 傍晚',
         desc='住处→孔雀湖 0.5 km 直线，步行 7 分钟；湖边逛一圈 → 来回咖啡·孔雀湖（孔雀湖→咖啡 1.1 km 直线，步行约 15 分钟）手冲歇脚，傍晚湖面光线最好；体力富余再环湖 9 km。',
         meta='孔雀湖 0.5 km 步行 7 分钟 · 孔雀湖→来回咖啡 1.1 km', meta_short='0.5 km · 1.1 km',
         nodes=['stay', 'peacock', 'xiaoyu'], node='xiaoyu', segs=['s-stay-peacock', 's-peacock-xiaoyu']),
    dict(id='d3a-end', time='18:30', day='d3', branch='A', layer='city',
         title='回住处 · 晚饭 / 二刷洗头',
         desc='来回咖啡→住处 1.1 km 直线，电驴 4 分钟 / 步行 15 分钟；晚饭村口或市区小店，想按就再约一次浪浪家 21:00（提前约）。',
         meta='咖啡→住处 1.1 km 直线', meta_short='1.1 km',
         nodes=['xiaoyu', 'stay'], node='stay', segs=[]),
    # Day 3 · B（区域图）
    dict(id='d3b-car', time='08:00', day='d3', branch='B', layer='region',
         title='包车出发 · 去瑞丽',
         desc='一日包车 ¥350–400/天（5 座，高速费另计，<b>提前 1–2 天约</b>，元旦可能上浮），08:00 到住处接（东边 芒晃村 村口）。',
         meta='芒市→瑞丽 ≈90 km · 包车 ¥350–400/天', meta_short='≈90 km · 包车',
         nodes=[], node='', segs=[], region_b=True),
    dict(id='d3b-moli', time='10:30', day='d3', branch='B', layer='region',
         title='莫里热带雨林',
         desc='携程 ¥35 起；2 km 木栈道 + 60 m 瀑布，备防蚊喷雾。',
         meta='瑞丽方向 · 携程 ¥35 起', meta_short='¥35 起',
         nodes=[], node='', segs=[], region_b=True),
    dict(id='d3b-yizhai', time='13:30', day='d3', branch='B', layer='region',
         title='瑞丽午饭 + 一寨两国',
         desc='勐卯宴 / 缅泰特优 → 一寨两国（携程 ¥40 起）→ 姐告口岸；边境带好身份证。',
         meta='一寨两国 ¥40 起 · 姐告口岸', meta_short='¥40 起',
         nodes=[], node='', segs=[], region_b=True),
    dict(id='d3b-back', time='17:00', day='d3', branch='B', layer='city',
         title='17:00 返芒市',
         desc='17:00 从瑞丽返程，约 2 小时回到市区（19:00 左右回到住处），晚上二刷最爱的小店或再做一次缅式洗头。',
         meta='车程约 2 小时 · 17:00 返程', meta_short='约 2 小时',
         nodes=['stay'], node='stay', segs=[]),
    # Day 3 · C
    dict(id='d3c-river', time='09:00', day='d3', branch='C', layer='city',
         title='上井坎榕树王 / 坝么瀑布',
         desc='半天包车看榕树王 + 瀑布（或孔雀谷 ¥65–98 含观光车）；从住处出发 ≈30 km，两人约 ¥300–400。',
         meta='≈30 km · 半天包车', meta_short='≈30 km',
         nodes=['stay'], node='stay', segs=['c-arrow'], view_w=720),
    dict(id='d3c-fapa', time='14:00', day='d3', branch='C', layer='city',
         title='法帕温泉解乏',
         desc='下午回法帕芒蚌明泉：¥68/人 + 押金 ¥20，私汤包间 ¥198/3h；自带泳衣泳帽。住处→法帕 7.5 km 直线，打车 15–20 分钟。',
         meta='住处→法帕 7.5 km 直线 · 打车 15–20 分钟', meta_short='7.5 km',
         nodes=['stay', 'fapa'], node='fapa', segs=['s-stay-cfapa']),
    dict(id='d3c-back', time='17:30', day='d3', branch='C', layer='city',
         title='回住处',
         desc='傍晚回城，晚上二刷小店或洗头收尾。法帕→住处 7.5 km 直线，打车 15–20 分钟。',
         meta='法帕→住处 7.5 km 直线', meta_short='7.5 km',
         nodes=['fapa', 'stay'], node='stay', segs=[]),
    # Day 4
    dict(id='d4-breakfast', time='08:45', day='d4', branch='', layer='city',
         title='烂路早点 + 手信',
         desc='<b>烂路早点</b> ¥15（<b>12 点售罄</b>；住处→早点 2.5 km 直线，电驴 8 分钟 / 打车 6 分钟）→ 芒里花圃 现烤鲜花饼 / 咖啡豆手信；10:30 前收好行李。',
         meta='住处→烂路早点 2.5 km 直线 · 电驴 8 分钟', meta_short='2.5 km · 电驴 8 分钟',
         nodes=['stay', 'zao'], node='zao', segs=['s-stay-zao']),
    dict(id='d4-airport', time='10:45', day='d4', branch='', layer='city',
         title='去芒市机场',
         desc='住处 → 德宏芒市机场 8.1 km 直线（车程约 10.2 km），打车 20–25 分钟；若 1/3 晚仍住听黛山，可用民宿<b>免费送机</b>（提前至少 1 天找酒店预约）。提前到机场值机。',
         meta='8.1 km 直线 · 打车 20–25 分钟（听黛山送机提前 1 天约）', meta_short='8.1 km · 20–25 分钟',
         nodes=['stay', 'airport'], node='airport', segs=['s-air-stay']),
    dict(id='d4-fly', time='13:00', day='d4', branch='', layer='region', flight='back', todo=True,
         title='返程 GY7318（待定）', tag='待定',
         desc='13:00 GY7318 → 14:35 贵阳；飞猪 2 人 ¥964（优先，余票少量），备选 3U6442 13:10 ¥1140；<b>等请假批复后立刻出票</b>。',
         meta='1/4 13:00 GY7318（待定）→ 14:35 贵阳 · 等请假批复', meta_short='待定 · 1h35m', dur=3300),
    dict(id='d4-home', time='14:35', day='d4', branch='', layer='region',
         title='落地贵阳 · 回家',
         desc='14:35 到贵阳 → 地铁约 50 分钟回家 → 先看猫的水粮与猫砂。',
         meta='地铁约 50 分钟 · 行程结束', meta_short='地铁 50 分钟', dur=2600),
]

DAY_LABEL = {
    'd1': ('Day 1 · 1/1 周五', '落地吃暖 + 银塔日落', C_GOLD),
    'd2': ('Day 2 · 1/2 周六', '早市烟火 + 午休 + 打跳', C_GREEN),
    'd3': ('Day 3 · 1/3 周日', 'A 温泉 / B 瑞丽 / C 近郊 三选一', C_TEAL),
    'd4': ('Day 4 · 1/4 周一', '慢收尾返贵阳', C_GOLD),
}


def city_view(st):
    if st.get('view_w'):
        w = st['view_w']
        cx, cy = P[st['node']]
    elif st['nodes']:
        pts = [P[k] for k in st['nodes']]
        for s in st['segs']:
            if s in SEG_BY_ID:
                pts.append(P[SEG_BY_ID[s][1]])
                pts.append(P[SEG_BY_ID[s][2]])
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        bw, bh = x1 - x0, y1 - y0
        w = max(360.0, bw + 190.0, (bh + 170.0) * 1.5)
        w = min(w, 880.0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    else:
        cx, cy, w = P['stay'][0], P['stay'][1], 420.0
    vh = w / 1.5
    if w >= CW:
        cx = CW / 2
    else:
        cx = max(w / 2, min(CW - w / 2, cx))
    if vh >= CH:
        cy = CH / 2
    else:
        cy = max(vh / 2, min(CH - vh / 2, cy))
    return round(cx), round(cy), round(w)


def region_view(st):
    if st.get('flight') or st.get('region_b'):
        if st.get('region_b'):
            cx, cy = (MS[0] + RL[0]) / 2, (MS[1] + RL[1]) / 2 + 20
            return round(cx), round(cy), 560
        cx, cy = (GY[0] + MS[0]) / 2, (GY[1] + MS[1]) / 2 + 20
        return round(cx), round(cy), 820
    return round(RW / 2), round(RH / 2), RW


for st in STEPS:
    if st['layer'] == 'city':
        vx, vy, vw = city_view(st)
    else:
        vx, vy, vw = region_view(st)
    st['vx'], st['vy'], st['vw'] = vx, vy, vw
    st.setdefault('dur', 2400)
    st.setdefault('todo', False)
    st.setdefault('tag', '')
    st.setdefault('segs', [])
    st.setdefault('nodes', [])
    st.setdefault('node', '')
    st.setdefault('flight', '')


# ---------- SVG ----------
def render_svg():
    city_b64 = base64.b64encode(open(os.path.join(HERE, CM['file']), 'rb').read()).decode('ascii')
    reg_b64 = base64.b64encode(open(os.path.join(HERE, RM['file']), 'rb').read()).decode('ascii')
    o = []
    a = o.append
    a('<svg id="map" class="map-svg mode-region" data-branch="A" viewBox="0 0 840 560" preserveAspectRatio="xMidYMid slice" role="img" aria-label="跨年芒市互动地图：城区底图叠加 Day1 金线、Day2 绿线、Day3 分支虚线、直线里程与节点；区域底图显示贵阳到芒市的去程与返程飞行弧线">')
    a('<defs>')
    a('<marker id="arrA" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="%s"/></marker>' % C_TEAL)
    a('<marker id="arrB" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="%s"/></marker>' % C_PURPLE)
    a('<marker id="arrC" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="%s"/></marker>' % C_BLUE)
    a('<filter id="halo" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="0" stdDeviation="1.6" flood-color="#FFFFFF" flood-opacity="0.95"/></filter>')
    a('</defs>')
    a('<rect x="0" y="0" width="840" height="560" fill="#EFEADF"/>')

    # ---- 城区层 ----
    a('<g id="cityWorld" class="world">')
    a('<image href="data:image/jpeg;base64,%s" x="0" y="0" width="%d" height="%d" preserveAspectRatio="none"/>' % (city_b64, CW, CH))
    # 路线段
    a('<g id="citySegs" fill="none" stroke-linecap="round" stroke-linejoin="round">')
    for sid, a1, b1, txt, col, style, day, br, step in SEGS:
        cls = 'seg seg-%s' % day
        if br:
            cls += ' ' + br
        dash = ' stroke-dasharray="7 5"' if style == 'dash' else ''
        mk = ' marker-end="url(#arrC)"' if sid == 's-stay-cfapa' else ''
        a('<path class="%s" data-seg="%s" data-step="%s" d="%s" stroke="%s"%s%s/>' % (
            cls, sid, step, seg_path(sid), col, dash, mk))
    a('<path class="seg seg-d3c only-c" data-seg="c-arrow" data-step="d3c-river" d="%s" stroke="%s" stroke-dasharray="7 5" marker-end="url(#arrC)"/>' % (C_ARROW, C_BLUE))
    a('</g>')
    a('<g id="cityMiles">')
    for m in mile_labels:
        x0, y0, x1, y1 = m['box']
        cls = 'mile ' + m['br'] if m['br'] else 'mile'
        a('<g class="%s" data-seg="%s" data-step="%s">' % (cls, m['sid'], m['step']))
        a('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4.5" fill="#FFFFFF" fill-opacity=".92" stroke="%s" stroke-opacity=".55" stroke-width="1"/>' % (
            x0, y0, x1 - x0, y1 - y0, m['color']))
        a('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="%.1f" font-weight="700" fill="%s">%s</text>' % (
            m['cx'], m['cy'] + MILE_FS * 0.36, FONT, MILE_FS, m['color'], esc(m['txt'])))
        a('</g>')
    a('</g>')
    # C 线出图说明
    a('<g class="only-c" data-seg="c-arrow" data-step="d3c-river">')
    a('<text x="1000" y="1000" text-anchor="end" font-family="%s" font-size="15" font-weight="700" fill="%s" stroke="#FFFFFF" stroke-width="4" paint-order="stroke">Day 3 C · 上井坎 / 坝么</text>' % (FONT, C_BLUE))
    a('<text x="1000" y="1018" text-anchor="end" font-family="%s" font-size="12" fill="%s" stroke="#FFFFFF" stroke-width="3.5" paint-order="stroke">≈30 km · 半天包车</text>' % (FONT, C_BLUE))
    a('</g>')
    # 节点
    node_colors = {
        'airport': C_GOLD, 'stay': C_GOLD, 'lunch1': C_GOLD, 'tree': C_GOLD, 'bodhi': C_GOLD,
        'silver': C_GOLD, 'gold': C_GOLD, 'dinner': C_GOLD, 'xwc': C_GOLD, 'lang': C_GOLD,
        'zao': C_GREEN, 'market': C_GREEN, 'lunch2': C_GREEN, 'book': C_GREEN, 'square': C_GREEN,
        'peacock': C_TEAL, 'xiaoyu': C_TEAL, 'fapa': C_TEAL,
    }
    a('<g id="cityNodes">')
    for k in ['airport', 'stay', 'lunch1', 'tree', 'bodhi', 'silver', 'gold', 'dinner', 'xwc', 'lang',
              'zao', 'market', 'lunch2', 'book', 'square', 'peacock', 'xiaoyu', 'fapa']:
        col = node_colors[k]
        a('<g class="node" data-node="%s" tabindex="0">' % k)
        a('<circle cx="%.1f" cy="%.1f" r="13" fill="transparent"/>' % P[k])
        a('<circle class="ring" cx="%.1f" cy="%.1f" r="11" fill="none" stroke="%s" stroke-width="2.5" opacity="0"/>' % (P[k][0], P[k][1], col))
        a('<circle cx="%.1f" cy="%.1f" r="5.5" fill="#FFFFFF" stroke="%s" stroke-width="3"/>' % (P[k][0], P[k][1], col))
        a('<circle cx="%.1f" cy="%.1f" r="2" fill="%s"/>' % (P[k][0], P[k][1], col))
        a('</g>')
    # 傣族古镇地标（不可点）
    a('<g class="landmark">')
    a('<circle cx="%.1f" cy="%.1f" r="5" fill="#FFFFFF" stroke="#9A8F7E" stroke-width="2.6"/>' % P['daizu'])
    a('<text x="%.1f" y="%.1f" font-family="%s" font-size="11" fill="%s" stroke="#FFFFFF" stroke-width="3" paint-order="stroke">傣族古镇</text>' % (
        P['daizu'][0] + 9, P['daizu'][1] + 4, FONT, C_MUTED))
    a('</g>')
    a('</g>')
    a('</g>')

    # ---- 区域层 ----
    gx, gy = GY
    mx, my = MS
    midx, midy = (gx + mx) / 2, (gy + my) / 2
    out_ctrl = (midx + 20, midy - 70)
    back_ctrl = (midx - 20, midy + 62)
    d_out = 'M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f' % (gx, gy, out_ctrl[0], out_ctrl[1], mx, my)
    d_back = 'M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f' % (mx, my, back_ctrl[0], back_ctrl[1], gx, gy)
    a('<g id="regionWorld" class="world">')
    a('<image href="data:image/jpeg;base64,%s" x="0" y="0" width="%d" height="%d" preserveAspectRatio="none"/>' % (reg_b64, RW, RH))
    a('<path id="flightOut" d="%s" fill="none" stroke="#C9A86A" stroke-width="3.2" stroke-dasharray="9 7" stroke-linecap="round"/>' % d_out)
    a('<path id="flightBack" d="%s" fill="none" stroke="%s" stroke-width="3.2" stroke-dasharray="9 7" stroke-linecap="round"/>' % (d_back, C_RED))
    # B 线箭头（区域图：芒市 → 瑞丽）
    bx, by = RL
    d_b = 'M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f' % (mx, my, (mx + bx) / 2, my + 26, bx, by)
    a('<g class="only-b">')
    a('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-dasharray="7 5" stroke-linecap="round" marker-end="url(#arrB)"/>' % (d_b, C_PURPLE))
    a('<circle cx="%.1f" cy="%.1f" r="5" fill="#FFFFFF" stroke="%s" stroke-width="2.6"/>' % (bx, by, C_PURPLE))
    a('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="13" font-weight="700" fill="%s" stroke="#FFFFFF" stroke-width="3.5" paint-order="stroke">瑞丽 ≈90 km</text>' % (
        bx + 18, by + 20, FONT, C_PURPLE))
    a('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="10.5" fill="%s" stroke="#FFFFFF" stroke-width="3" paint-order="stroke">Day 3 B · 包车 ¥350–400/天</text>' % (
        bx + 48, by + 36, FONT, C_PURPLE))
    a('</g>')
    # 贵阳 / 芒市 节点
    a('<g class="rnode" data-node="gy">')
    a('<circle cx="%.1f" cy="%.1f" r="14" fill="transparent"/>' % (gx, gy))
    a('<circle cx="%.1f" cy="%.1f" r="6.5" fill="#FFFFFF" stroke="%s" stroke-width="3.4"/>' % (gx, gy, C_GREEN))
    a('<circle cx="%.1f" cy="%.1f" r="2.2" fill="%s"/>' % (gx, gy, C_GREEN))
    a('<text x="%.1f" y="%.1f" text-anchor="end" font-family="%s" font-size="17" font-weight="700" fill="%s" stroke="#FFFFFF" stroke-width="4.5" paint-order="stroke">贵阳</text>' % (
        gx - 10, gy + 1, FONT, C_GREEN))
    a('<text x="%.1f" y="%.1f" text-anchor="end" font-family="%s" font-size="10.5" fill="%s" stroke="#FFFFFF" stroke-width="3" paint-order="stroke">26.65N · 106.63E</text>' % (
        gx - 10, gy + 15, FONT, C_MUTED))
    a('</g>')
    a('<g class="rnode" data-node="ms">')
    a('<circle cx="%.1f" cy="%.1f" r="14" fill="transparent"/>' % (mx, my))
    a('<circle cx="%.1f" cy="%.1f" r="6.5" fill="#FFFFFF" stroke="%s" stroke-width="3.4"/>' % (mx, my, C_GOLD))
    a('<circle cx="%.1f" cy="%.1f" r="2.2" fill="%s"/>' % (mx, my, C_GOLD))
    a('<text x="%.1f" y="%.1f" text-anchor="start" font-family="%s" font-size="16" font-weight="700" fill="%s" stroke="#FFFFFF" stroke-width="4.5" paint-order="stroke">芒市机场</text>' % (
        mx + 11, my + 1, FONT, C_GOLD))
    a('<text x="%.1f" y="%.1f" text-anchor="start" font-family="%s" font-size="10.5" fill="%s" stroke="#FFFFFF" stroke-width="3" paint-order="stroke">24.40N · 98.53E</text>' % (
        mx + 11, my + 15, FONT, C_MUTED))
    a('</g>')
    # 飞机图标（初始藏起，JS 定位）
    plane_d = 'M11,0 L3,-1.7 L1,-8 L-1.2,-8 L-0.4,-1.8 L-6,-1.2 L-8.6,-5 L-10.2,-5 L-8.6,0 L-10.2,5 L-8.6,5 L-6,1.2 L-0.4,1.8 L-1.2,8 L1,8 L3,1.7 Z'
    a('<g id="planeOut" class="plane" style="display:none"><g transform="scale(1.25)"><circle r="12" fill="#FFFFFF" fill-opacity=".6"/><path d="%s" fill="%s" stroke="#FFFFFF" stroke-width="1.2"/></g></g>' % (plane_d, C_GOLD))
    a('<g id="planeBack" class="plane" style="display:none"><g transform="scale(1.25)"><circle r="12" fill="#FFFFFF" fill-opacity=".6"/><path d="%s" fill="%s" stroke="#FFFFFF" stroke-width="1.2"/></g></g>' % (plane_d, C_RED))
    a('</g>')
    a('</svg>')
    return '\n'.join(o), city_b64, reg_b64


def render_step(st):
    cls = ['step']
    if st['todo']:
        cls.append('todo')
    if st['branch']:
        cls.append('br')
    segs = ','.join(st['segs'])
    nodes = ','.join(st['nodes'])
    tag = '<span class="tag %s">%s</span>' % (st.get('tag_cls', 'todo-tag'), st['tag']) if st['tag'] else ''
    branch_tag = '<span class="tag br-tag">%s</span>' % BRANCH_NAME[st['branch']] if st['branch'] else ''
    return (
        '<div class="%s" id="step-%s" data-id="%s" data-day="%s" data-branch="%s" data-layer="%s" '
        'data-vx="%d" data-vy="%d" data-vw="%d" data-segs="%s" data-nodes="%s" data-node="%s" '
        'data-flight="%s" data-dur="%d" data-time="%s" data-title="%s" data-meta="%s" data-chip="%s">\n'
        '  <div class="st-time">%s</div>\n'
        '  <div class="st-body">\n'
        '    <div class="st-title">%s%s</div>\n'
        '    <div class="st-desc">%s</div>\n'
        '    <div class="st-meta">%s</div>\n'
        '  </div>\n'
        '</div>\n'
    ) % (
        ' '.join(cls), st['id'], st['id'], st['day'], st['branch'], st['layer'],
        st['vx'], st['vy'], st['vw'], segs, nodes, st['node'],
        st['flight'], st['dur'], esc(st['time']), esc(st['title']), esc(st.get('meta_attr', st['meta'])), esc(NODE_NAME.get(st['node'], '')),
        esc(st['time']), esc(st['title']), branch_tag + tag, st['desc'], esc(st['meta']),
    )


def render_steps():
    out = []
    last_day = None
    for st in STEPS:
        if st['day'] != last_day:
            last_day = st['day']
            lab, sub, col = DAY_LABEL[st['day']]
            out.append('<div class="day-sep" data-day="%s"><b style="color:%s">%s</b><span>%s</span></div>' % (
                st['day'], col, lab, sub))
        out.append(render_step(st))
    return '\n'.join(out)


def render_nav():
    return {'NODE_POS': json.dumps({k: [round(v[0], 1), round(v[1], 1)] for k, v in P.items()}, ensure_ascii=False)}


SVG, CITY_B64, REG_B64 = render_svg()
STEPS_HTML = render_steps()
NODE_POS_JSON = render_nav()['NODE_POS']

CSS = '''
:root{--bg:#FAF6F0;--surface:#FFFFFF;--warm:#FFF8EE;--green:#1F4E3D;--green-soft:#EBF2EE;--gold:#D48A3B;--gold-soft:#FBF1E3;--red:#B84A39;--red-soft:#FDF0EE;--text:#2A2723;--muted:#6E675C;--line:#E6DDD0;--radius:14px;--shadow:0 2px 10px rgba(31,78,61,.06)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.7 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;padding-bottom:40px}
a{color:var(--green)}
header{background:linear-gradient(135deg,#1A4334 0%,#1F4E3D 65%,#28624D 100%);color:#FFF;padding:20px 18px 16px}
.kicker{display:inline-block;font-size:11px;letter-spacing:1.2px;background:rgba(255,255,255,.14);padding:2px 8px;border-radius:20px}
header h1{margin:8px 0 4px;font-size:23px;letter-spacing:.5px}
header p{margin:0;font-size:12.5px;opacity:.88}
.top-todo{margin:10px 0 0;background:rgba(184,74,57,.92);color:#FFF;border-radius:10px;padding:7px 11px;font-size:12.5px;line-height:1.6}
nav.tabs{position:sticky;top:0;z-index:20;display:flex;gap:6px;background:var(--bg);padding:8px 14px;border-bottom:1px solid var(--line)}
nav.tabs a{flex:1;text-align:center;text-decoration:none;padding:8px 6px;border-radius:10px;font-weight:600;font-size:14px;color:var(--muted);background:#F1EAE0}
nav.tabs a.cur{background:var(--green);color:#FFF}
main{max-width:760px;margin:0 auto;padding:12px 14px 10px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:14px 16px;margin:12px 0}
.card h2{margin:0 0 8px;font-size:17px;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.card h3{margin:12px 0 6px;font-size:15px}
.small{font-size:12.5px;color:var(--muted)}
.tag{display:inline-block;font-size:11px;font-weight:700;padding:1px 7px;border-radius:20px;vertical-align:middle}
.tag.meta{background:#EFE9DF;color:var(--muted)}
.tag.todo-tag{background:var(--red-soft);color:var(--red);border:1px solid #EBC4BC}
.tag.br-tag{background:var(--green-soft);color:var(--green);margin-left:6px}
.tag.ok-tag{background:var(--green-soft);color:var(--green)}
.tag.opt-tag{background:var(--gold-soft);color:#8a5620}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{text-align:left;vertical-align:top;padding:7px 8px;border-bottom:1px solid var(--line)}
table.kv th{width:30%;font-weight:600;color:#4a443b;white-space:nowrap}
td.gold{color:var(--gold);font-weight:700}
.box{border-radius:10px;padding:10px 12px;margin:8px 0;font-size:13.5px;background:#F7F3EC;border-left:3px solid #C9B08A}
.box.green{background:var(--green-soft);border-left-color:var(--green)}
.box.warn{background:var(--red-soft);border-left-color:var(--red)}
.box.gold{background:var(--gold-soft);border-left-color:var(--gold)}
footer{max-width:760px;margin:0 auto;padding:8px 16px 24px;font-size:12px;color:var(--muted)}
.next{display:block;text-decoration:none;background:var(--green);color:#FFF;border-radius:12px;text-align:center;padding:12px;font-weight:700;margin:16px 0 2px}
code{background:#F1EAE0;border-radius:5px;padding:0 4px;font-size:12.5px}
/* ---- 互动地图 ---- */
#map-card{padding:14px 12px}
.map-wrap{position:relative;width:100%;height:clamp(240px,56vw,470px);border-radius:12px;overflow:hidden;border:1px solid #E6DDD0;background:#EFEADF}
.map-svg{display:block;width:100%;height:100%}
.world{transform-origin:0 0;transition:transform .8s cubic-bezier(.3,.65,.3,1),opacity .35s ease;opacity:0;pointer-events:none}
.world.instant{transition:none}
.map-svg.mode-city #cityWorld{opacity:1;pointer-events:auto}
.map-svg.mode-region #regionWorld{opacity:1;pointer-events:auto}
#map[data-branch="A"] .only-b,#map[data-branch="A"] .only-c,#map[data-branch="B"] .only-a,#map[data-branch="B"] .only-c,#map[data-branch="C"] .only-a,#map[data-branch="C"] .only-b{display:none}
.seg{stroke-width:4;opacity:.25;transition:opacity .45s ease,stroke-width .45s ease;filter:drop-shadow(0 0 1.5px #FFFFFF);cursor:pointer}
.seg.on{opacity:1;stroke-width:7}
.mile{opacity:.26;transition:opacity .45s ease;cursor:pointer}
.mile.on{opacity:1}
.node{cursor:pointer}
.node .ring{transition:opacity .3s ease}
.node.on .ring{opacity:.95;animation:pulse 1.6s ease-in-out infinite}
@keyframes pulse{0%,100%{r:11}50%{r:15}}
.landmark{pointer-events:none}
.plane{pointer-events:none}
#flightOut,#flightBack{opacity:.3;transition:opacity .4s ease}
#flightOut.f-on,#flightBack.f-on{opacity:1}
.map-hud{position:absolute;left:8px;top:8px;max-width:66%;background:rgba(255,255,255,.94);border:1px solid var(--line);border-left:4px solid var(--gold);border-radius:10px;padding:5px 10px 6px;box-shadow:0 2px 8px rgba(31,78,61,.12);pointer-events:none;z-index:2}
.map-hud.todo{border-left-color:var(--red);background:rgba(253,240,238,.96)}
.hud-time{font-size:12px;font-weight:800;color:var(--gold);letter-spacing:.3px}
.map-hud.todo .hud-time{color:var(--red)}
.hud-title{font-size:13px;font-weight:700;line-height:1.35}
.hud-meta{font-size:11px;color:var(--muted);line-height:1.4}
.map-chip{position:absolute;display:none;transform:translate(-50%,-150%);background:#2A2723;color:#FFF;font-size:11.5px;font-weight:600;padding:2px 9px;border-radius:16px;white-space:nowrap;pointer-events:none;transition:left .8s cubic-bezier(.3,.65,.3,1),top .8s cubic-bezier(.3,.65,.3,1);z-index:3;box-shadow:0 2px 6px rgba(0,0,0,.2)}
.map-chip:after{content:"";position:absolute;left:50%;bottom:-5px;margin-left:-4px;border:4px solid transparent;border-top-color:#2A2723}
.map-legend{display:flex;flex-wrap:wrap;gap:5px 12px;margin-top:9px;font-size:12px;color:var(--muted)}
.map-legend span{display:inline-flex;align-items:center;gap:5px}
.map-legend i{display:inline-block;width:22px;height:0;border-top:3px solid #D48A3B;border-radius:2px}
.map-legend i.d2{border-top-color:#1F4E3D}
.map-legend i.d3a{border-top:3px dashed #2F8F83}
.map-legend i.d3b{border-top:3px dashed #7A5C9E}
.map-legend i.d3c{border-top:3px dashed #3C6E9F}
.map-legend i.todo-line{border-top:3px dashed #B84A39}
.map-note{margin:6px 0 0;line-height:1.55;font-size:11.5px}
.map-ctrl{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:9px}
.map-ctrl button{font:inherit;font-size:13px;font-weight:700;border:1px solid var(--line);background:#FFFDF9;color:var(--text);border-radius:10px;padding:7px 12px;cursor:pointer;min-height:38px}
.map-ctrl button:hover{border-color:var(--gold)}
#btnPlay{background:var(--green);color:#FFF;border-color:var(--green);flex:1 1 auto;min-width:130px}
#btnPlay.playing{background:var(--gold);border-color:var(--gold)}
#btnPrev,#btnNext{min-width:46px;padding:7px 10px}
#stepCounter{font-size:12.5px;color:var(--muted);font-variant-numeric:tabular-nums}
.branch-switch{display:inline-flex;align-items:center;gap:4px;font-size:12px;color:var(--muted);margin-left:auto}
.branch-switch button{padding:5px 8px;min-height:32px;font-size:12px;font-weight:600;border-radius:8px;background:#F1EAE0;border-color:transparent}
.branch-switch button.on{background:var(--green);color:#FFF;border-color:var(--green)}
.steps{position:relative;margin-top:10px;max-height:62vh;overflow-y:auto;border-top:1px solid var(--line);padding-top:4px;-webkit-overflow-scrolling:touch}
.day-sep{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px;margin:10px 0 4px;padding:2px 4px;font-size:13px}
.day-sep:first-child{margin-top:2px}
.day-sep span{font-size:12px;color:var(--muted)}
.step{display:flex;gap:10px;padding:8px 10px 8px 8px;border:1px solid transparent;border-left:3px solid #D9D0C2;border-radius:10px;margin:4px 0;cursor:pointer;background:#FFFDF9;transition:background .25s ease,border-color .25s ease,box-shadow .25s ease}
.step:hover{background:#FAF5EC}
.step[data-day="d1"]{border-left-color:#E8C99D}
.step[data-day="d2"]{border-left-color:#9DBFAE}
.step[data-day="d3"]{border-left-color:#9AD1C8}
.step[data-day="d4"]{border-left-color:#E8C99D}
.step.on{background:var(--gold-soft);border-color:var(--gold);box-shadow:0 2px 8px rgba(212,138,59,.18)}
.step.on[data-day="d2"]{background:var(--green-soft);border-color:var(--green)}
.step.todo{border-left:3px solid var(--red);background:#FFF8F6}
.step.todo.on{background:var(--red-soft);border-color:var(--red);box-shadow:0 2px 8px rgba(184,74,57,.18)}
.st-time{flex:0 0 52px;font-size:12.5px;font-weight:800;color:var(--gold);line-height:1.5;padding-top:1px;font-variant-numeric:tabular-nums}
.step[data-day="d2"] .st-time{color:var(--green)}
.step.todo .st-time{color:var(--red)}
.st-body{flex:1;min-width:0}
.st-title{font-size:14px;font-weight:700;line-height:1.45}
.st-desc{font-size:12.5px;line-height:1.6;color:#4a443b;margin-top:1px}
.st-meta{font-size:11.5px;color:var(--muted);margin-top:2px}
@media(max-width:600px){
  main{padding:10px 10px 8px}
  .card{padding:12px 12px}
  #map-card{padding:12px 10px}
  header{padding:16px 14px 13px}
  header h1{font-size:20px}
  .steps{max-height:58vh}
  .branch-switch{margin-left:0;width:100%;justify-content:flex-start}
  .step{gap:8px;padding:7px 8px}
  .st-time{flex-basis:46px;font-size:12px}
  .table{font-size:12.5px}
  .map-hud{left:6px;top:6px;max-width:58%;padding:3px 7px 4px;border-left-width:3px}
  .hud-time{font-size:10.5px}
  .hud-title{font-size:11.5px;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .hud-meta{font-size:10px;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .map-chip{font-size:10.5px;padding:1px 7px}
}
'''.strip()

JS = r'''
(function(){
  var VW=840, VH=560;
  var CITY={w:1440,h:1029}, REGION={w:900,h:514};
  var NODE_POS=__NODE_POS__;
  var map=document.getElementById('map');
  var wrap=document.getElementById('mapWrap');
  var cityWorld=document.getElementById('cityWorld');
  var regionWorld=document.getElementById('regionWorld');
  var stepsBox=document.getElementById('steps');
  var allSteps=Array.prototype.slice.call(document.querySelectorAll('.step'));
  var hud=document.getElementById('mapHud');
  var hudTime=document.getElementById('hudTime');
  var hudTitle=document.getElementById('hudTitle');
  var hudMeta=document.getElementById('hudMeta');
  var chip=document.getElementById('mapChip');
  var counter=document.getElementById('stepCounter');
  var playBtn=document.getElementById('btnPlay');
  var branch='A', cur=-1, mode='', playing=false, timer=null;
  var viewCity={x0:0,y0:0,s:1};
  var planeState={mode:'',raf:0};
  function visibleSteps(){
    return allSteps.filter(function(el){
      var b=el.getAttribute('data-branch');
      return !b || b===branch;
    });
  }
  function clamp(v,a,b){ return Math.max(a, Math.min(b, v)); }
  function viewFor(el, mw, mh){
    var vx=parseFloat(el.getAttribute('data-vx'));
    var vy=parseFloat(el.getAttribute('data-vy'));
    var vw=parseFloat(el.getAttribute('data-vw'));
    var vh=vw*VH/VW;
    var x0, y0;
    if(vw>=mw){ x0=(mw-vw)/2; } else { x0=clamp(vx-vw/2, 0, mw-vw); }
    if(vh>=mh){ y0=(mh-vh)/2; } else { y0=clamp(vy-vh/2, 0, mh-vh); }
    return {x0:x0, y0:y0, s:VW/vw};
  }
  function applyTransform(g, v, instant){
    var tx=-v.x0*v.s, ty=-v.y0*v.s;
    if(instant){ g.classList.add('instant'); }
    g.style.transform='translate('+tx.toFixed(2)+'px,'+ty.toFixed(2)+'px) scale('+v.s.toFixed(4)+')';
    if(instant){ void g.getBoundingClientRect(); g.classList.remove('instant'); }
  }
  function placeChip(el){
    var node=el.getAttribute('data-node');
    if(!node || el.getAttribute('data-layer')!=='city' || !NODE_POS[node]){ chip.style.display='none'; return; }
    var p=NODE_POS[node];
    var bx=p[0]*viewCity.s - viewCity.x0*viewCity.s;
    var by=p[1]*viewCity.s - viewCity.y0*viewCity.s;
    var r=wrap.getBoundingClientRect();
    var sc=Math.max(r.width/VW, r.height/VH);
    var ox=(r.width-VW*sc)/2, oy=(r.height-VH*sc)/2;
    var x=ox+bx*sc, y=oy+by*sc;
    chip.textContent=el.getAttribute('data-chip')||node;
    chip.style.display='block';
    chip.style.left=clamp(x, 64, r.width-64)+'px';
    chip.style.top=clamp(y, 36, r.height-12)+'px';
  }
  function setActiveMap(el){
    var layer=el.getAttribute('data-layer')||'city';
    var segs=(el.getAttribute('data-segs')||'').split(',').filter(Boolean);
    var nodes=(el.getAttribute('data-nodes')||'').split(',').filter(Boolean);
    var i, j, list;
    list=map.querySelectorAll('.seg.on');
    for(i=0;i<list.length;i++) list[i].classList.remove('on');
    list=map.querySelectorAll('.mile.on');
    for(i=0;i<list.length;i++) list[i].classList.remove('on');
    list=map.querySelectorAll('.node.on');
    for(i=0;i<list.length;i++) list[i].classList.remove('on');
    for(i=0;i<segs.length;i++){
      var sg=segs[i];
      var seg=map.querySelector('.seg[data-seg="'+sg+'"]'); if(seg) seg.classList.add('on');
      var ms=map.querySelectorAll('.mile[data-seg="'+sg+'"]');
      for(j=0;j<ms.length;j++) ms[j].classList.add('on');
    }
    for(i=0;i<nodes.length;i++){
      var nd=map.querySelector('.node[data-node="'+nodes[i]+'"]'); if(nd) nd.classList.add('on');
    }
    var fo=document.getElementById('flightOut'), fb=document.getElementById('flightBack');
    var fl=el.getAttribute('data-flight')||'';
    if(fo) fo.classList.toggle('f-on', fl==='out');
    if(fb) fb.classList.toggle('f-on', fl==='back');
    var mw=layer==='city'?CITY.w:REGION.w, mh=layer==='city'?CITY.h:REGION.h;
    var g=layer==='city'?cityWorld:regionWorld;
    var v=viewFor(el, mw, mh);
    if(layer==='city') viewCity=v;
    if(mode!==layer){
      mode=layer;
      map.setAttribute('class','map-svg mode-'+layer);
      applyTransform(g, v, true);
    } else {
      applyTransform(g, v, false);
    }
    placeChip(el);
  }
  function startPlane(kind){
    var planeOut=document.getElementById('planeOut');
    var planeBack=document.getElementById('planeBack');
    var pathOut=document.getElementById('flightOut');
    var pathBack=document.getElementById('flightBack');
    if(planeState.mode===kind) return;
    cancelAnimationFrame(planeState.raf);
    planeState.mode=kind||'';
    planeOut.style.display = kind==='out' ? '' : 'none';
    planeBack.style.display = kind==='back' ? '' : 'none';
    if(!kind) return;
    var path = kind==='out' ? pathOut : pathBack;
    var plane = kind==='out' ? planeOut : planeBack;
    var len = path.getTotalLength();
    var dur = 3200, gap = 800;
    var t0 = performance.now();
    function tick(now){
      if(planeState.mode!==kind) return;
      var e=(now-t0)%(dur+gap);
      var p=Math.min(1, e/dur);
      var pe=p<0.5 ? 2*p*p : 1-Math.pow(-2*p+2,2)/2;
      var s=len*pe;
      var pt=path.getPointAtLength(s);
      var pa=path.getPointAtLength(Math.max(0, s-6));
      var pb=path.getPointAtLength(Math.min(len, s+6));
      var ang=Math.atan2(pb.y-pa.y, pb.x-pa.x)*180/Math.PI;
      plane.setAttribute('transform','translate('+pt.x.toFixed(1)+','+pt.y.toFixed(1)+') rotate('+ang.toFixed(1)+')');
      planeState.raf=requestAnimationFrame(tick);
    }
    planeState.raf=requestAnimationFrame(tick);
  }
  function scrollToStep(el){
    var top = el.offsetTop - stepsBox.clientHeight/2 + el.offsetHeight/2;
    if(top<0) top=0;
    if(stepsBox.scrollTo){ stepsBox.scrollTo({top:top, behavior:'smooth'}); }
    else { stepsBox.scrollTop=top; }
  }
  function selectStep(el, noScroll){
    var steps=visibleSteps();
    var idx=steps.indexOf(el);
    if(idx<0){
      var b=el.getAttribute('data-branch');
      if(b){ setBranch(b); steps=visibleSteps(); idx=steps.indexOf(el); }
      if(idx<0) return;
    }
    cur=idx;
    var i;
    for(i=0;i<allSteps.length;i++) allSteps[i].classList.toggle('on', allSteps[i]===el);
    setActiveMap(el);
    hudTime.textContent=el.getAttribute('data-time')||'';
    hudTitle.textContent=el.getAttribute('data-title')||'';
    hudMeta.textContent=el.getAttribute('data-meta')||'';
    hud.classList.toggle('todo', el.classList.contains('todo'));
    counter.textContent=(cur+1)+' / '+steps.length;
    startPlane(el.getAttribute('data-flight')||'');
    if(!noScroll) scrollToStep(el);
  }
  function setBranch(b){
    branch=b;
    var btns=document.querySelectorAll('#branchSwitch button');
    for(var i=0;i<btns.length;i++) btns[i].classList.toggle('on', btns[i].getAttribute('data-b')===b);
    map.setAttribute('data-branch', b);
    for(var k=0;k<allSteps.length;k++){
      var eb=allSteps[k].getAttribute('data-branch');
      allSteps[k].style.display = (!eb || eb===b) ? '' : 'none';
    }
  }
  function stopPlay(){
    playing=false;
    if(timer){ clearTimeout(timer); timer=null; }
    playBtn.textContent='▶ 播放路线';
    playBtn.classList.remove('playing');
  }
  function schedule(){
    if(timer) clearTimeout(timer);
    var steps=visibleSteps();
    var el=steps[cur];
    if(!el) return;
    var dur=parseInt(el.getAttribute('data-dur')||'2400',10);
    timer=setTimeout(function(){
      if(!playing) return;
      var st=visibleSteps();
      if(cur>=st.length-1){ stopPlay(); return; }
      selectStep(st[cur+1], false);
      schedule();
    }, dur);
  }
  function togglePlay(){
    if(playing){ stopPlay(); return; }
    playing=true;
    playBtn.textContent='⏸ 暂停';
    playBtn.classList.add('playing');
    var steps=visibleSteps();
    if(cur<0 || cur>=steps.length-1){ selectStep(steps[0], false); }
    schedule();
  }
  playBtn.addEventListener('click', togglePlay);
  document.getElementById('btnPrev').addEventListener('click', function(){
    stopPlay(); var st=visibleSteps(); if(cur>0) selectStep(st[cur-1], false);
  });
  document.getElementById('btnNext').addEventListener('click', function(){
    stopPlay(); var st=visibleSteps(); if(cur<st.length-1) selectStep(st[cur+1], false);
  });
  document.getElementById('branchSwitch').addEventListener('click', function(e){
    var b=e.target.getAttribute && e.target.getAttribute('data-b');
    if(!b || b===branch) return;
    stopPlay();
    var prev=allSteps[cur];
    setBranch(b);
    var st=visibleSteps();
    if(prev && prev.getAttribute('data-branch') && prev.getAttribute('data-branch')!==b){
      var first=st.filter(function(s){return s.getAttribute('data-branch')===b;})[0];
      selectStep(first||st[0], false);
    } else if(prev){
      selectStep(prev, true);
    } else {
      selectStep(st[0], false);
    }
  });
  stepsBox.addEventListener('click', function(e){
    var t=e.target, s=null;
    while(t && t!==stepsBox){ if(t.classList && t.classList.contains('step')){ s=t; break; } t=t.parentNode; }
    if(!s) return;
    stopPlay();
    selectStep(s, false);
  });
  function nodeStep(node){
    var vis=visibleSteps(), i;
    for(i=0;i<vis.length;i++) if(vis[i].getAttribute('data-node')===node) return vis[i];
    for(i=0;i<allSteps.length;i++) if(allSteps[i].getAttribute('data-node')===node) return allSteps[i];
    return null;
  }
  map.addEventListener('click', function(e){
    var t=e.target, el=null;
    while(t && t!==map){
      if(t.getAttribute){
        var node=t.getAttribute('data-node');
        if(node && node!=='gy' && node!=='ms' && t.classList && t.classList.contains('node')){
          el=nodeStep(node); if(el) break;
        }
        var seg=t.getAttribute('data-seg');
        if(seg){
          var sid=t.getAttribute('data-step');
          if(!sid){ el=null; }
          else { el=document.getElementById('step-'+sid); if(el) break; }
        }
        if(node==='ms'){ el=document.getElementById('step-d1-land'); break; }
        if(node==='gy'){ el=document.getElementById('step-d4-home'); break; }
      }
      t=t.parentNode;
    }
    if(el){ stopPlay(); selectStep(el, false); }
  });
  window.addEventListener('resize', function(){
    var st=visibleSteps();
    if(cur>=0 && st[cur]) placeChip(st[cur]);
  });
  var first=visibleSteps()[0];
  if(first) selectStep(first, true);
})();
'''.replace('__NODE_POS__', NODE_POS_JSON)


def render_page():
    html = '''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>跨年芒市 · 躺吃慢游攻略</title>
<style>
__CSS__
</style>
</head>
<body>
<header>
  <span class="kicker">2027 跨年 · 两人总略 · 攻略</span>
  <h1>跨年芒市 · 躺吃慢游攻略</h1>
  <p>2027-01-01 周五 → 01-04 周一 · 2 人 · 3 晚住芒市 + 1/3 弹性开关 · 预算约 ¥5000</p>
  <div class="top-todo">⏳ 待定红标：1/4（周一）请假批复 → 立刻买返程票 · 1/2–1/3 两晚住宿到芒市再看（1/1 已订听黛山 ¥217 含双早，1/2 12:00 前退房） · 1/3 开关 1/2 晚 21:00 拍板 · 12/31 前约听黛山 1/1 免费接机</div>
</header>
<nav class="tabs"><a class="cur" href="index.html">一 · 攻略</a><a href="pending.html">二 · 预算与准备</a></nav>
<main>

<div class="card" id="map-card">
  <h2>互动路线 <span class="small">上面地图 · 下面行程步骤 · 点击相互对应</span></h2>
  <div class="map-wrap" id="mapWrap">
__SVG__
    <div class="map-hud" id="mapHud">
      <div class="hud-time" id="hudTime">08:05</div>
      <div class="hud-title" id="hudTitle"></div>
      <div class="hud-meta" id="hudMeta"></div>
    </div>
    <div class="map-chip" id="mapChip"></div>
  </div>
  <div class="map-legend">
    <span><i></i>Day 1 金色实线</span>
    <span><i class="d2"></i>Day 2 绿色实线</span>
    <span><i class="d3a"></i>Day 3 A 温泉（青虚线）</span>
    <span><i class="d3b"></i>Day 3 B 瑞丽（紫虚线）</span>
    <span><i class="d3c"></i>Day 3 C 近郊（蓝虚线）</span>
    <span><i class="todo-line"></i>红标 = 未定项</span>
  </div>
  <p class="small map-note">底图 © Esri World Street Map · 数据 © OpenStreetMap contributors · 段上为点位间直线里程（实际略长）；坐标：百度地图 POI / 携程酒店定位（BD-09 已转 WGS84），住处听黛山取携程 hotelId 116911796 定位，丙午街集市取丙午路与德瑞路交叉口街段中心（±50 m） · 点地图节点或线路可跳到对应步骤。</p>
  <div class="map-ctrl">
    <button id="btnPlay" type="button">▶ 播放路线</button>
    <button id="btnPrev" type="button" aria-label="上一步">⏮</button>
    <button id="btnNext" type="button" aria-label="下一步">⏭</button>
    <span id="stepCounter"></span>
    <div class="branch-switch" id="branchSwitch">1/3 分支：<button type="button" data-b="A" class="on">A 温泉</button><button type="button" data-b="B">B 瑞丽</button><button type="button" data-b="C">C 近郊</button></div>
  </div>
  <div class="steps" id="steps">
__STEPS__
  </div>
</div>

<div class="card">
  <h2>行程速览 <span class="tag meta">12/31 更新</span> <a class="small" href="#map-card">看互动地图 ↑</a></h2>
  <table class="kv">
    <tr><th>去程（已出票）</th><td><b>1/1 10:20 DR5325</b> 贵阳 T2 → 12:10 德宏芒市<br><span class="small">2 人 ¥1031 · 免费托运 15kg/人 · 无餐食 · <b>09:50 值机截载</b></span></td></tr>
    <tr><th>返程（待定）</th><td>1/4 13:00 <b>GY7318</b>（¥482/人，2 人 ¥964，余票少量）优先；备选 3U6442 13:10（¥570/人，2 人 ¥1140）<br><span class="small">携程对照：GY7318 2 人 ¥1100–1140（贵 ¥136 起）；3U6442 ¥1140 持平 → 第 2 页有对照表</span></td></tr>
    <tr><th>住宿</th><td><b>1/1 晚已订：听黛山•傣式木楼美宿（勐焕大金塔•芒晃村景区店）¥217 已付、含 1/2 双早 2 份</b>（黍离·大床｜对花窗 35–38㎡，1.8m 大床；14:00 后入住、<b>1/2 12:00 前退房</b>；1/1 18:00 前免费取消，之后 ¥108.5）<br><span class="small">旧单 禾一·SERENE ¥207.51 已取消并退款；<b>1/2–1/3 两晚到芒市再看</b>，单晚备选：一枕云 ¥168 / 柒柒小筑 ¥216 / 梵溪花园 ¥260 双早 / PERO品睿 ¥322 / 篱笆宿 ¥395 / 云起私汤 ¥410 双早 / 屿上 ¥514 双早 / 全季 ¥652 → 第 2 页有价表</span></td></tr>
    <tr><th>1/3 弹性开关</th><td>A 法帕温泉躺平（上午场）/ B 瑞丽 + 边境包车 / C 近郊野趣；1/2 晚 21:00 按体感拍板（地图上方可切 A/B/C 看路线）</td></tr>
    <tr><th>主基调</th><td>不赶景点：逛早市、吃小吃、喝咖啡、泡温泉、骑电驴、拍胶片；以听黛山为圆心，少折返</td></tr>
  </table>
  <div class="box green"><b>为什么这样排：</b>芒市很小，核心点位半天可逛完，重头戏是吃、喝咖啡、晒太阳和放松。现在住 <b>听黛山</b>（芒晃村村，金塔银塔脚下、孔雀湖 0.5 km 步行 7 分钟）：Day 1 不出东边（住处拍照 → 孔雀湖 → 银塔日落 → 金塔 → 市区晚饭/夜市/洗头）；Day 2 上午进城赶早市、午前回住处退房，傍晚书店看日落、晚上广场打跳；Day 3 按开关 A/B/C 从住处出发。12 月白天约 20℃，早晚和风口很冷，穿洋葱叠穿。</div>
</div>

<div class="card" id="stay-card">
  <h2>住处亮点 &amp; 拍照时段 <span class="small">听黛山•傣式木楼美宿 · 4.8 分</span></h2>
  <table class="kv">
    <tr><th>什么店</th><td>听黛山•傣式木楼美宿（勐焕大金塔•芒晃村景区店）· 2023 年开业 · 两层<b>傣式木楼 + 中式庭院</b>，芒晃村 73 号（600 多年傣族古村），金塔银塔脚下。<br><span class="small">携程 4.8（367 条，卫生 4.9）· 永安 4.8（376 条）· 标签：免费接送机 / 茶道体验 / 自助早餐 / <b>拍照出片</b> / 中式庭院 / 管家服务 / 免费停车</span></td></tr>
    <tr><th>住的这间</th><td>黍离·大床｜<b>对花窗</b>（35–38㎡ 二层，1.8m 大床，傣家景 + 零压记忆枕 + 客房冰箱）；浴室：浴缸或淋浴、浴袍、化妆放大镜、24h 热水、吹风机、拖鞋。<b>1/2 双早 2 份已含</b>（08:00–10:00，单买 ¥38/人）。</td></tr>
    <tr><th>亮点</th><td>① 傣式木楼 + 中式庭院，绿意盎然（住客：「傣式木楼+中式庭院美得不要不要的」「院子也很舒服」）② 一楼公区大：茶台免费泡各种茶、咖啡厅/酒吧、管家；二楼电动摇椅（住客：「很喜欢二楼的电动摇椅」）③ 住客：「就在芒晃村里，周边超多家妆造，想出拍的可以住这里」④ 免费接送机（提前至少 1 天约）、免费行李寄存 ⑤ 4.8 分关键词：环境优雅 104 / 提供接送 50 / 早餐很棒 44（「傣族大姐早餐煮的米线和饵丝……满满的傣族风味」）</td></tr>
    <tr><th>拍照时段</th><td><b>08:00 前</b> 村巷 + 木楼晨光：游客未到，最安静（早餐 08:00 起）<br><b>14:30–16:30</b> 对花窗 + 庭院：花窗光影、傣家景，一楼走廊/院中暖光<br><b>傍晚亮灯后</b> 公区茶台 / 木楼灯下，蓝调时刻<br><b>夜里</b> 房内浴缸（房型带浴缸时）+ 花窗暖灯（慢门/高感）<br><span class="small">避开 09:30–17:00 村巷游客/妆造高峰（住客评价：「来芒晃村拍照打卡的游客比较多」）</span></td></tr>
    <tr><th>只拍 3 张</th><td>① <b>对花窗框景人像</b>：二层房内，窗棂做前景框、窗外傣家屋脊/远山做背景（XF35 F2，F2.8）② <b>木楼外观 + 庭院</b>：一楼仰拍两层傣式木楼与屋檐绿植，人站走廊/院中 ③ <b>08:00 前村巷晨光</b>（或夜里浴缸暖灯）：交代「住在傣寨里」</td></tr>
  </table>
</div>

<div class="card">
  <h2>吃 &amp; 放松清单 <span class="small">大众点评人数 / 人均</span></h2>
  <table class="kv">
    <tr><th>早点</th><td><b>烂路早点</b> ¥15（12 点售罄）· 银家早点 · 林氏圆子（圆子饵丝 + 甩粑粑）· 兰英锅贴（农垦路）</td></tr>
    <tr><th>正餐</th><td>品德宏·孔雀宴 ¥62 · 梦幻德宏 ¥51 · 勐焕傣家 ¥61 · 小瓦碴厨房 ¥85 · 爱华手抓饭 ¥45 · 圣亚庄园 ¥49 · 乔岩保应烧烤 ¥56</td></tr>
    <tr><th>咖啡 / 甜品</th><td>勐焕老奶冷饮店 ¥15（泡鲁达、牛油果奶昔，偏甜可说少糖）· 阿喝咖啡（菩提店）· 来回咖啡（孔雀湖店）· 雷牙让书店 · 桔 Orange 民谣酒馆</td></tr>
    <tr><th>放松</th><td><b>浪浪家缅式洗头屋</b>（6 店，人均 ¥73–99，人保路店到 24:00，需预约）· 棒棒洗头屋 / 秀秀家（备选）· <b>芒蚌明泉（法帕温泉）</b></td></tr>
    <tr><th>云游畅骑电驴</th><td>24.9–33 元/天 · 48 元/2 天 · 免费换电 · 任意门店还车（两人各 1 辆）</td></tr>
    <tr><th>避雷</th><td>秀华建水菊花烧烤（近期连差评，又贵又咸）· 网红大树屋咖啡（人多不禁烟）· 瑞丽活螃蟹总店 / 缅甸烧烤 ¥85（口碑争议）· 丙午街周一大集药材摊</td></tr>
  </table>
  <div class="box green"><b>点菜口诀</b>：撒撇（柠檬撒入门、苦撒本地）· 景颇鬼鸡 · 手抓饭 · 酸扒菜 · 牛扒烀 · 香茅草排骨 · 过手米线 · 铜瓢牛肉 · 稀豆粉 · 甩粑粑 · 牛肉饵丝。</div>
</div>

<div class="card">
  <h2>机位 &amp; 器材</h2>
  <table class="kv">
    <tr><th>富士 X-T30 + XF 35mm F2</th><td>等效约 53mm，主场：胶片私服人像、小院光影、美食特写、老街人文。阳光 / 银塔 / 小院用 Classic Chrome 或 Reala Ace（高光 -1、阴影 -1、R+2 B-2）；早市 / 夜市用 Classic Neg，F2–F2.8。</td></tr>
    <tr><th>Insta360 Ace Pro</th><td>超广角 + 防水，主场：Vlog A-roll、电驴骑行 POV、双人自拍、大建筑全景、温泉雾气 / 雨林水景。白天 4K30/60 + FlowState（Linear/Dewarp 拍人、ActionView 拍 POV），夜市与亮灯切 PureVideo。</td></tr>
    <tr><th>8 大机位</th><td>听黛山（木楼外观 / 对花窗 / 庭院 / 浴缸）· 勐焕银塔（16:15 入，日落 + 亮灯）· 大金塔外圈 · 菩提街 + 黄墙 + 树包塔（顺路可选）· 孔雀湖 + 来回咖啡 · 丙午街集市 + 早点店 · 法帕温泉（高湿）· 瑞丽 + 边境（B 线）</td></tr>
    <tr><th>Vlog 片名</th><td>《2027 逃去 20℃ 的边境小城：用 72 小时把胃喂饱》· 画面统一 9:16 竖屏 · 4 幕：反差开场 / 胃很忙三场盲测 / 慢与野高光 / 跨年仪式收尾</td></tr>
  </table>
  <div class="box green"><b>90 秒不打架法</b>：每个点位 30s Ace Pro 空镜环境音 → 30s Ace Pro 动态走入镜头 → 30s 富士定格硬照。<b>风口禁口播</b>：银塔、金塔、电驴风噪大，口播移到室内饭桌、小院或书店。</div>
</div>

<div class="card">
  <h2>行前 &amp; 路上实用贴士</h2>
  <ul style="margin:0;padding-left:18px;font-size:13.5px">
    <li><b>穿搭</b>：白天约 20℃、早晚与风口冷 → 浅色长裙 / 针织 + 防风外套或轻羽绒，墨镜帽子 + 好走鞋；温泉与泳池需泳衣泳帽。</li>
    <li><b>随身证件</b>：身份证原件随身带（瑞丽边境备查）；不租民族服，私服出片。</li>
    <li><b>民航 3C</b>：充电宝要有清晰 3C 标识且 ≤100Wh，充电宝与相机 / Ace Pro 锂电池一律随身，严禁托运。</li>
    <li><b>边境合规</b>：禁无人机，不拍哨所与执勤人员；佛寺着装得体。</li>
    <li><b>时间红线</b>：早点店 6 点开、卖完 12 点前就收；丙午街集市 12 点收摊；1/4 周一大集避开药材摊。</li>
    <li><b>打车</b>：芒市城区小，起步价绕城；法帕温泉晚上回程不好打车，建议傍晚前回或让店家帮叫车（住处→法帕 7.5 km 直线，打车 15–20 分钟）。</li>
    <li><b>听黛山免费接送机</b>：提前至少 1 天联系酒店预约（1/1 12:10 落地接机；若续住到 1/3 晚可约 1/4 送机）；入住前酒店会记录航班信息。</li>
  </ul>
</div>

<a class="next" href="pending.html">看第 2 页 · 预算与准备（预算表 + 准备事项表）→</a>
</main>
<footer>跨年芒市 · 两人总略 · 攻略页 · 2026-12-30 更新 v4.0（换住听黛山·傣式木楼美宿：锚点重排动线、重算里程）· 价格与信息为当日实查，出行前请以平台与门店为准</footer>
<script>
__JS__
</script>
</body>
</html>
'''
    return (html.replace('__CSS__', CSS).replace('__SVG__', SVG)
                .replace('__STEPS__', STEPS_HTML).replace('__JS__', JS))


def main():
    html = render_page()
    open(INDEX, 'w', encoding='utf-8').write(html)
    print('index.html bytes:', os.path.getsize(INDEX))
    print('steps:', len(STEPS), 'visible A:', len([s for s in STEPS if not s['branch'] or s['branch'] == 'A']),
          'todo:', len([s for s in STEPS if s['todo']]))


if __name__ == '__main__':
    main()
