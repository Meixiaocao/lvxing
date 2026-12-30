# -*- coding: utf-8 -*-
"""生成 pending.html：预算表 + 准备事项表（可勾选，localStorage）+ 精简待定项与数据缺口。

用法：python tools/build_map.py && python tools/build_pending.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
OUT = os.path.join(SITE, 'pending.html')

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
nav.tabs{position:sticky;top:0;z-index:20;display:flex;gap:6px;background:var(--bg);padding:8px 14px;border-bottom:1px solid var(--line)}
nav.tabs a{flex:1;text-align:center;text-decoration:none;padding:8px 6px;border-radius:10px;font-weight:600;font-size:14px;color:var(--muted);background:#F1EAE0}
nav.tabs a.cur{background:var(--green);color:#FFF}
main{max-width:760px;margin:0 auto;padding:12px 14px 10px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:14px 16px;margin:12px 0}
.card h2{margin:0 0 8px;font-size:17px;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.card h3{margin:14px 0 6px;font-size:15px}
.small{font-size:12.5px;color:var(--muted)}
.tag{display:inline-block;font-size:11px;font-weight:700;padding:1px 7px;border-radius:20px;vertical-align:middle}
.tag.meta{background:#EFE9DF;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{text-align:left;vertical-align:top;padding:7px 8px;border-bottom:1px solid var(--line)}
.box{border-radius:10px;padding:10px 12px;margin:8px 0;font-size:13.5px;background:#F7F3EC;border-left:3px solid #C9B08A}
.box.green{background:var(--green-soft);border-left-color:var(--green)}
.box.warn{background:var(--red-soft);border-left-color:var(--red)}
.box.gold{background:var(--gold-soft);border-left-color:var(--gold)}
footer{max-width:760px;margin:0 auto;padding:8px 16px 24px;font-size:12px;color:var(--muted)}
.next{display:block;text-decoration:none;background:var(--green);color:#FFF;border-radius:12px;text-align:center;padding:12px;font-weight:700;margin:16px 0 2px}
code{background:#F1EAE0;border-radius:5px;padding:0 4px;font-size:12.5px}
/* 预算表 */
.budget table{table-layout:fixed}
.budget th:nth-child(1),.budget td:nth-child(1){width:19%}
.budget th:nth-child(2),.budget td:nth-child(2){width:46%}
.budget th:nth-child(3),.budget td:nth-child(3){width:17%;white-space:nowrap}
.budget th:nth-child(4),.budget td:nth-child(4){width:18%}
.amt{font-weight:800;color:var(--text);font-variant-numeric:tabular-nums}
.st{display:inline-block;font-size:11px;font-weight:700;padding:1px 7px;border-radius:20px;white-space:nowrap}
.st.paid{background:var(--green-soft);color:var(--green)}
.st.todo{background:var(--red-soft);color:var(--red)}
.st.hold{background:var(--gold-soft);color:#8a5620}
.sum{border:1px solid var(--line);border-radius:12px;overflow:hidden;margin-top:12px}
.sum .row{display:flex;justify-content:space-between;gap:10px;padding:8px 12px;border-top:1px solid var(--line);font-size:13px;flex-wrap:wrap}
.sum .row:first-child{border-top:0;background:#F7F3EC;font-weight:700}
.sum .row b{font-variant-numeric:tabular-nums}
.sum .rest{color:var(--green);font-weight:700}
.sum .over{color:var(--red);font-weight:700}
.sum .tot{background:var(--gold-soft)}
/* 准备事项 */
.progress-wrap{display:flex;align-items:center;gap:10px;margin:6px 0 10px;flex-wrap:wrap}
.progress{flex:1 1 160px;height:8px;border-radius:6px;background:#EFE9DF;overflow:hidden;min-width:120px}
.progress i{display:block;height:100%;width:0;background:var(--green);border-radius:6px;transition:width .3s ease}
#progressText{font-size:12.5px;font-weight:700;color:var(--green);font-variant-numeric:tabular-nums;white-space:nowrap}
#btnReset{font:inherit;font-size:12px;border:1px solid var(--line);background:#FFFDF9;color:var(--muted);border-radius:8px;padding:4px 10px;cursor:pointer}
table.prep{table-layout:fixed}
table.prep th.c-chk,table.prep td.c-chk{width:34px;text-align:center;padding-left:2px;padding-right:2px}
table.prep th.c-when,table.prep td.c-when{width:86px;font-size:12px;color:var(--gold);font-weight:700;font-variant-numeric:tabular-nums}
table.prep th.c-note,table.prep td.c-note{width:33%;font-size:12px;color:var(--muted)}
table.prep thead th{font-size:12px;color:var(--muted);font-weight:700;border-bottom:2px solid var(--line)}
table.prep tr.todo-row td{background:#FFF8F6}
table.prep tr.todo-row td.c-when{color:var(--red)}
table.prep tr.done td{opacity:.55}
table.prep tr.done .item{text-decoration:line-through}
.chk{width:18px;height:18px;accent-color:#1F4E3D;cursor:pointer;margin:2px 0 0}
.item{font-size:13px;font-weight:600;line-height:1.55}
.item .why{display:block;font-weight:400;color:var(--muted);font-size:12px;line-height:1.55}
.pill-red{display:inline-block;font-size:10.5px;font-weight:700;padding:0 6px;border-radius:20px;background:var(--red-soft);color:var(--red);margin-right:4px;vertical-align:1px}
.remind{font-size:12.5px;color:var(--muted);margin:8px 0 0}
.gap li{margin:3px 0}
@media(max-width:600px){
  main{padding:10px 10px 8px}
  .card{padding:12px 12px}
  header{padding:16px 14px 13px}
  header h1{font-size:20px}
  table{font-size:12.5px}
  .budget th,.budget td{padding:6px 4px}
  .budget th:nth-child(1),.budget td:nth-child(1){width:17%}
  .budget th:nth-child(2),.budget td:nth-child(2){width:40%}
  .budget th:nth-child(3),.budget td:nth-child(3){width:23%;font-size:11.5px}
  .budget th:nth-child(4),.budget td:nth-child(4){width:20%}
  .amt{font-size:12px}
  table.prep th,table.prep td{padding:6px 4px}
  table.prep th.c-when,table.prep td.c-when{width:62px;font-size:11px}
  table.prep th.c-note,table.prep td.c-note{width:29%}
}
'''.strip()

BUDGET_ROWS = [
    ('去程机票 DR5325',
     '1/1 10:20 贵阳 T2 → 12:10 德宏芒市；2 人 ¥1031 已出票，15kg 托运/人、无餐，09:50 值机截载',
     '¥1031', '<span class="st paid">已付</span>'),
    ('返程机票 1/4',
     '飞猪 GY7318 <b>¥964</b>（优先，余票少量）/ 飞猪 3U6442 ¥1140 / 携程 2 人 ¥1100–1140',
     '¥964–1140', '<span class="st todo">待定</span><br><span class="small">等请假批复</span>'),
    ('住宿 3 晚',
     '1/1 晚 听黛山·傣式木楼美宿 <b>¥217 已付</b>（含 1/2 双早 2 份，1/2 12:00 前退房）+ 1/2、1/3 到芒市再看（单晚备选 一枕云 ¥168 / 柒柒小筑 ¥216 / 梵溪花园 ¥260 双早 / PERO品睿 ¥322 / 云起私汤 ¥410 双早）',
     '¥553–1037', '<span class="st paid">¥217 已付</span><br><span class="st todo">2 晚到店再定</span>'),
    ('餐饮',
     '人均 ¥50–100/天 × 4 天 × 2 人（1/2 听黛山双早已含）',
     '¥400–800', '<span class="st hold">预留</span>'),
    ('门票 + 温泉',
     '银塔 ¥38 起 ×2 / 法帕 ¥68/人（+押金 ¥20 可退）/ 私汤包间 ¥198/3h；珍奇园 ¥38–40 已从主线删（可选）',
     '¥210–410', '<span class="st hold">预留</span>'),
    ('电驴 + 打车 + 洗头 + 咖啡',
     '云游畅骑 24.9–33/天、48/2 天；浪浪家 ¥73–99/人；打车起步价绕城（听黛山接机/送机免费）',
     '¥300–500', '<span class="st hold">预留</span>'),
    ('1/3 若选 B：包车',
     '瑞丽一日包车 ¥350–400/天（5 座，提前 1–2 天约，元旦可能上浮）',
     '+¥350–400', '<span class="st hold">预留</span>'),
]

# 各档合计（与上表逐项相加一致）
T1 = 1031 + 964 + 553 + 400 + 210 + 300    # 最省：听黛山 217 + 一枕云 168×2
T2 = 1031 + 964 + 651 + 600 + 315 + 400    # 续住听黛山：217×3 晚
T3 = 1031 + 964 + 737 + 600 + 315 + 400    # 舒适：听黛山 217 + 梵溪 260×2 双早
TQ = 1031 + 964 + 861 + 600 + 315 + 400    # 品质：听黛山 217 + PERO 322×2
T4 = 1031 + 1140 + 1037 + 800 + 410 + 500 + 400  # 上限：含 B 包车（云起私汤 410×2）
BUDGET = 5000

SUM_ROWS = [
    ('最省档', '听黛山 ¥217 + 一枕云 ¥168×2 + 飞猪返程 ¥964 + 餐饮 400 + 门票温泉 210 + 杂项 300', T1),
    ('续住听黛山档', '听黛山 ¥217×3 晚（按 1/1 价续住、含 2 天双早）+ 飞猪返程 ¥964 + 餐饮 600 + 门票温泉 315 + 杂项 400', T2),
    ('舒适档（梵溪双早）', '听黛山 ¥217 + 梵溪 ¥260×2 双早 + 飞猪返程 ¥964 + 餐饮 600 + 门票温泉 315 + 杂项 400', T3),
    ('品质档（PERO 品睿）', '听黛山 ¥217 + PERO 品睿 ¥322×2 + 飞猪返程 ¥964 + 餐饮 600 + 门票温泉 315 + 杂项 400', TQ),
    ('上限（含 B 包车）', '听黛山 ¥217 + 云起私汤 ¥410×2 + 返程 ¥1140 + 餐饮 800 + 门票温泉 410 + 杂项 500 + 包车 400', T4),
]


def sum_html():
    out = []
    for name, formula, val in SUM_ROWS:
        diff = BUDGET - val
        rest = ('<span class="rest">距 ¥%d 还剩 ¥%d</span>' % (BUDGET, diff)) if diff >= 0 else (
            '<span class="over">超出 ¥%d</span>' % (-diff))
        out.append('<div class="row"><span><b>%s</b> ＝ ¥%d<br><span class="small">%s</span></span><span>%s</span></div>' % (
            name, val, formula, rest))
    return '\n'.join(out)


PREP = [
    # id, 事项, 详注, 何时, 状态或备注, 是否红标
    ('r1', '周一（1/4）请假批复 → 立刻买返程票',
     '批复后马上锁飞猪 GY7318 ¥964（余票少量）；不行就 3U6442 ¥1140（两家同价）',
     '1/4 周一', '等批复', True),
    ('r4', '12/31 前约听黛山免费接机（1/1 12:10 落地）',
     '携程标签/住客评价：免费接送机（专车），需提前至少 1 天联系酒店预约；入住前酒店会记录航班信息；没约到就打车 20–25 分钟（8.1 km 直线）',
     '12/31 前', '提前 1 天预约', True),
    ('r2', '1/2、1/3 两晚住宿到芒市再看（1/2 当天定）',
     '续住听黛山按当天价（1/1 是 ¥217 含双早）/ 一枕云 ¥168 / 柒柒小筑 ¥216 / 梵溪花园 ¥260 双早 / PERO品睿 ¥322 / 篱笆宿 ¥395 / 云起私汤 ¥410 双早 / 屿上 ¥514 双早 / 全季 ¥652（12/30 20:10 单晚实查）',
     '1/2 上午', '1/1 听黛山已订 ¥217；1/2 12:00 前退房', True),
    ('r3', '1/3 开关（A 温泉 / B 瑞丽 / C 近郊）',
     '按体感拍板；选 B 当晚约次日包车 ¥350–400/天（提前 1–2 天锁车，08:00 到住处接）',
     '1/2 晚 21:00', '待定', True),
    ('r5', '听黛山 1/2 双早 + 12:00 前退房',
     '含双早 2 份（餐厅 08:00–10:00；单买 ¥38/人，傣族大姐现煮米线/饵丝）；<b>12:00 前退房</b>（比常见 14:00 早 2 小时），收好行李、前台免费寄存；1/1 18:00 前免费取消，之后扣 ¥108.5',
     '1/2 08:00–12:00', '12:00 前退房', False),
    ('p13', '住处拍照时段（听黛山）',
     '08:00 前村巷/木楼晨光（游客未到）· 14:30–16:00 对花窗 + 庭院 · 夜里浴缸/灯下木楼；只拍 3 张：对花窗框景 / 木楼外观 + 庭院 / 清晨村巷或浴缸夜景',
     '1/1 14:50、1/2 08:00', '亮点与机位见第 1 页「住处亮点 & 拍照时段」', False),
    ('p14', '旧单 禾一·SERENE ¥207.51 已取消并退款',
     '12/30 晚确认已退；无需再操作，也不占预算',
     '已处理', '已取消并退款 ¥207.51', False),
    ('p1', '福福 80 小时留守',
     '喂食器满粮 + 备电 / 饮水机满水 + 1 只防打翻敞口水碗 / 两盆猫砂 / 房门挡住防反锁 / 双通道验证：自建监控 + 米家 App',
     '12/31 21:00', '出发前夜逐项打勾', False),
    ('p2', '今晚回家连家里 Wi-Fi 拉起监控服务',
     'go2rtc 1984/8554 + xiaomi-ptz 1986 + 开机自启，实测能看画面、能转云台',
     '12/30 晚', '今晚必做', False),
    ('p3', '充电宝 3C 标识 ≤100Wh',
     '有清晰 3C 标志，随身携带不托运',
     '12/31 21:00', '民航红线', False),
    ('p4', '富士 X-T30 + XF35 F2 配件',
     '电池 / 内存卡 / 擦布',
     '12/31 21:00', '装包前核对', False),
    ('p5', 'Ace Pro 配件',
     '电池 + 挂脖 / 车把夹 + 快拆',
     '12/31 21:00', '装包前核对', False),
    ('p6', '泳衣泳帽', '法帕温泉必带（现场买 ¥199 一套且款式老）', '12/31 晚', '打包', False),
    ('p7', '早起洗漱分钟数 → 倒推闹钟', '8:05–8:15 出门；闹钟 = 出门时间 −（洗漱 + 换衣 + 最后打包）', '12/31 晚', '定死闹钟', False),
    ('p8', '提前预约浪浪家洗头', '人保路店营业到 24:00，约 21:30 时段', '12/31 前', '务必预约', False),
    ('p9', '身份证原件', '随身带（瑞丽边境备查）', '1/1 08:05', '出门前摸口袋', False),
    ('p10', '防蚊喷雾 / 墨镜帽子 / 防风外套', '早晚与风口冷，洋葱叠穿', '12/31 晚', '打包', False),
    ('p11', '水电燃气、门窗、垃圾', '出门前逐项检查', '1/1 08:05', '出门前', False),
    ('p12', '内存卡格式化、相机电池充满', '富士 + Ace Pro 两块电池都充满', '12/31 晚', '睡前', False),
]


def prep_html():
    rows = []
    for pid, item, detail, when, note, red in PREP:
        cls = ' class="todo-row"' if red else ''
        pill = '<span class="pill-red">待办</span>' if red else ''
        rows.append(
            '<tr%s><td class="c-chk"><input class="chk" type="checkbox" data-id="%s" aria-label="%s"></td>'
            '<td><div class="item">%s%s<span class="why">%s</span></div></td>'
            '<td class="c-when">%s</td><td class="c-note">%s</td></tr>' % (
                cls, pid, item.replace('"', '&quot;'), pill, item, detail, when, note))
    return '\n'.join(rows)


def budget_html():
    return '\n'.join(
        '<tr><td><b>%s</b></td><td>%s</td><td class="amt">%s</td><td>%s</td></tr>' % r
        for r in BUDGET_ROWS)


HOUSING = [
    ('听黛山•傣式木楼美宿（续住，按当天价）', '¥217（1/1 价·含双早）', '—', '已订 1/1；1/2 12:00 前退房，续住按当天价问前台；4.8·367，木楼/对花窗/免费接送机'),
    ('一枕云·花园（大金塔店）', '¥168 无早', '—', '4.8·213，26㎡，20:00 前免费取消，顶楼看金塔'),
    ('柒柒小筑（傣族古镇景区店）', '¥216 无早', '—', '4.9·782，25㎡，入住当天 12:00 前免费取消，可租电动车'),
    ('梵溪花园（傣族古镇店）', '¥260 双早', '—', '4.8·245，29㎡ 2m 床，含双早最低到手价，18:00 前免费取消'),
    ('PERO 品睿（广场·湖心岛）', '¥322 无早', '—', '4.8·1110，30–32㎡，23:59 前免费取消，隔音稳、广场旁'),
    ('篱笆宿（金塔店）', '¥395 无早', '¥399 起', '4.8·125，30㎡ 双床，无早；携程更便宜且可免费取消'),
    ('云起民宿（傣族古镇店）', '¥410 双早', '—', '4.8·205，49㎡ 房内私汤泡池家庭房，含双早，取消窗口仅 30 分钟'),
    ('屿上 USUN（芒市广场店）', '¥514 双早', '—', '4.7·3704，含接机 1 次 + 延迟退房 14:00 + 下午茶'),
    ('全季（芒市广场店）', '¥652 无早', '—', '4.7·1808，30–35㎡，广场旁，连锁标准化'),
]


def housing_html():
    return '\n'.join(
        '<tr><td>%s</td><td class="amt">%s</td><td>%s</td><td class="small">%s</td></tr>' % r
        for r in HOUSING)


RETURN = [
    ('GY7318 13:00 → 14:35 贵阳 T2', '飞猪 ¥964（余票少量，优先）', '携程 ¥1100–1140（贵 ¥136 起）', '2 人价；携程为特惠券包/标准产品'),
    ('3U6442 13:10 → 14:45 贵阳 T3', '飞猪 ¥1140（余票充足）', '携程 ¥1140（持平）', '2 人价；备选'),
]


def return_html():
    return '\n'.join(
        '<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td class="small">%s</td></tr>' % r
        for r in RETURN)


JS = r'''
(function(){
  var KEY=String.fromCharCode(109,120,95,112,114,101,112,95,99,104,101,99,107,115,95,118,49);
  var boxes=Array.prototype.slice.call(document.querySelectorAll('.chk'));
  var state={};
  try{ state=JSON.parse(localStorage.getItem(KEY)||'{}')||{}; }catch(e){ state={}; }
  function save(){ try{ localStorage.setItem(KEY, JSON.stringify(state)); }catch(e){} }
  function rowOf(el){ var t=el; while(t && t.tagName!=='TR'){ t=t.parentNode; } return t; }
  function update(){
    var done=0, total=boxes.length;
    for(var i=0;i<boxes.length;i++){
      var id=boxes[i].getAttribute('data-id');
      var on=!!state[id];
      boxes[i].checked=on;
      var row=rowOf(boxes[i]);
      if(row) row.classList.toggle('done', on);
      if(on) done++;
    }
    var pct=total? Math.round(done/total*100):0;
    document.getElementById('progressText').textContent='已完成 '+done+' / '+total+'（'+pct+'%）';
    document.getElementById('barFill').style.width=pct+'%';
  }
  for(var i=0;i<boxes.length;i++){
    boxes[i].addEventListener('change', function(){
      var id=this.getAttribute('data-id');
      if(this.checked){ state[id]=1; } else { delete state[id]; }
      save(); update();
    });
  }
  document.getElementById('btnReset').addEventListener('click', function(){
    state={}; save(); update();
  });
  window.addEventListener('pageshow', update);
  update();
})();
'''.strip()


def render_page():
    html = '''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>跨年芒市 · 预算与准备</title>
<style>
__CSS__
</style>
</head>
<body>
<header>
  <span class="kicker">2027 跨年 · 两人总略 · 预算与准备</span>
  <h1>跨年芒市 · 预算与准备</h1>
  <p>2 人 · 3 晚 · 总预算 ¥5000 · 1/1 已订听黛山 ¥217（含双早）· 1/2–1/3 到芒市再看 · 红标 = 待定</p>
</header>
<nav class="tabs"><a href="index.html">一 · 攻略</a><a class="cur" href="pending.html">二 · 预算与准备</a></nav>
<main>

<div class="card budget" id="budget">
  <h2>预算表 <span class="small">两人总预算 ¥5000 · 已付 + 估算区间</span></h2>
  <table>
    <thead><tr><th>项目</th><th>方案</th><th>预估金额</th><th>状态</th></tr></thead>
    <tbody>
__BUDGET_ROWS__
    </tbody>
  </table>
  <div class="sum">
    <div class="row"><span>合计估算区间（2 人）</span><span><b>¥__T1__–__T4__</b></span></div>
__SUM__
    <div class="row tot"><span>对比总预算 ¥__BUDGET_TOTAL__</span><span>最省 ¥__T1__ / 续住听黛山 ¥__T2__ / 舒适 ¥__T3__ / 品质 ¥__TQ__ 均在 ¥5000 内；上限档（含 B 包车）¥__T4__ 超出 ¥__OVER__</span></div>
  </div>
  <p class="small" style="margin:8px 0 0">已付：去程机票 ¥1031 + 1/1 晚听黛山 ¥217（含 1/2 双早）= ¥1248；1/2–1/3 两晚到芒市再看（住宿 3 晚合计按 ¥217 + 两晚 ¥168–410 估算 = ¥553–1037），餐饮/门票/杂项为预留估算。旧单 禾一·SERENE ¥207.51 已取消并退款。若走飞猪 ¥40 机酒联订，需 1/29 前在飞猪订酒店。</p>
</div>

<div class="card" id="prep">
  <h2>准备事项表 <span class="small">勾选后自动记住（本机浏览器）</span></h2>
  <div class="progress-wrap">
    <div class="progress"><i id="barFill"></i></div>
    <span id="progressText">已完成 0 / __PREPCOUNT__</span>
    <button id="btnReset" type="button">清空勾选</button>
  </div>
  <table class="prep">
    <thead><tr><th class="c-chk">✓</th><th>事项</th><th class="c-when">何时</th><th class="c-note">状态或备注</th></tr></thead>
    <tbody>
__PREP__
    </tbody>
  </table>
  <p class="remind">已挂 3 条提醒：12/31 21:00 行前夜检查 · 1/2 10:00、1/3 10:00 旅途中遥看猫粮水与画面。</p>
</div>

<div class="card">
  <h2>待定项与数据缺口 <span class="tag meta">精简版</span></h2>
  <h3>1/2–1/3 单晚备选（1 间 2 成人 1 晚含税，12/30 20:10 实查）</h3>
  <table>
    <thead><tr><th>民宿</th><th>携程 1 晚</th><th>飞猪</th><th>结论 / 备注</th></tr></thead>
    <tbody>
__HOUSING__
    </tbody>
  </table>
  <p class="small" style="margin:6px 0 0">携程价为 12/30 晚登录态；1/1 听黛山已订 ¥217（含 1/2 双早）；1/2、1/3 两晚到芒市再看，价与房态以当天为准（详表 调研/酒店复核-v4-0101单晚.md）。</p>

  <h3>1/4 返程票对照（芒市 → 贵阳）</h3>
  <table>
    <thead><tr><th>航班</th><th>飞猪</th><th>携程</th><th>备注</th></tr></thead>
    <tbody>
__RETURN__
    </tbody>
  </table>

  <h3>数据缺口（待补 / 待确认）</h3>
  <ul class="gap" style="margin:0;padding-left:18px;font-size:13px">
    <li><b>同程价</b>：同店同日期 3 晚需登录，未取得。</li>
    <li><b>未具名民宿</b>：傣族古镇边花园庭院、宝藏民宿两篇正文未写店名，未确证在售店。</li>
    <li><b>点评营业时间 / 门牌</b>：云游畅骑营业时间、浪浪家各分店门牌被验证码拦截，以到店或电话为准。</li>
    <li><b>法帕私汤元旦价</b>：包间 ¥198/3h 为近期价，2027 元旦当日价待电话确认。</li>
    <li><b>1/2–1/3 两晚未定</b>：续住听黛山 1/2 价、其余备选 1/2 晚实时价与房态需当天再看；听黛山 4.8 分 367 条已有实评（住客：晚上安静、早餐米线/饵丝好、免费接送机），冬季制热/热水以到店为准。</li>
  </ul>
</div>

<a class="next" href="index.html">← 回第 1 页 · 攻略（互动地图 + 行程步骤）</a>
</main>
<footer>跨年芒市 · 两人总略 · 预算与准备 · 2026-12-30 更新 v4.0（换住听黛山 ¥217 含双早，住宿与合计重算）· 不含个人姓名、证件、订单号与家庭地址</footer>
<script>
__JS__
</script>
</body>
</html>
'''
    # 用直接拼接避免 % 格式化冲突
    html = html.replace('__CSS__', CSS)
    html = html.replace('__BUDGET_ROWS__', budget_html())
    html = html.replace('__SUM__', sum_html())
    html = html.replace('__PREP__', prep_html())
    html = html.replace('__HOUSING__', housing_html())
    html = html.replace('__RETURN__', return_html())
    html = html.replace('__JS__', JS)
    html = html.replace('__T1__', str(T1)).replace('__T2__', str(T2)).replace('__T3__', str(T3)).replace('__T4__', str(T4))
    html = html.replace('__BUDGET_TOTAL__', str(BUDGET)).replace('__OVER__', str(T4 - BUDGET))
    html = html.replace('__TQ__', str(TQ)).replace('__PREPCOUNT__', str(len(PREP)))
    return html


def main():
    html = render_page()
    open(OUT, 'w', encoding='utf-8').write(html)
    print('pending.html bytes:', os.path.getsize(OUT), 'totals:', T1, T2, T3, T4)


if __name__ == '__main__':
    main()
