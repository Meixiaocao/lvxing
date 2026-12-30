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
     '携程 梵溪 ¥780 双早 / 一枕云 ¥531 / PERO品睿 ¥886 / 篱笆宿 ¥1187 / 森活野社 ¥1452 / 全季 ¥1526；飞猪对照 ¥940–1561',
     '¥531–1561', '<span class="st todo">待定</span><br><span class="small">再想想</span>'),
    ('餐饮',
     '人均 ¥50–100/天 × 4 天 × 2 人',
     '¥400–800', '<span class="st hold">预留</span>'),
    ('门票 + 温泉',
     '银塔 ¥38 起 / 珍奇园 ¥38–40 / 法帕 ¥68/人 / 私汤包间 ¥198/3h',
     '¥230–400', '<span class="st hold">预留</span>'),
    ('电驴 + 打车 + 洗头 + 咖啡',
     '云游畅骑 24.9–33/天、48/2 天；浪浪家 ¥73–99/人；打车起步绕城',
     '¥300–500', '<span class="st hold">预留</span>'),
    ('1/3 若选 B：包车',
     '瑞丽一日包车 ¥350–400/天（5 座，提前 1–2 天约，元旦可能上浮）',
     '+¥350–400', '<span class="st hold">预留</span>'),
]

# 三档合计（与上表逐项相加一致）
T1 = 1031 + 964 + 531 + 400 + 230 + 300   # 最省
T2 = 1031 + 964 + 780 + 600 + 315 + 400   # 梵溪 + 飞猪返程
T3 = 1031 + 964 + 1526 + 600 + 315 + 400  # 全季 + 飞猪返程（典型）
T4 = 1031 + 1140 + 1561 + 800 + 400 + 500 + 400  # 上限：含 B 包车
BUDGET = 5000

SUM_ROWS = [
    ('最省档', '一枕云 ¥531 + 飞猪返程 ¥964 + 餐饮 400 + 门票温泉 230 + 杂项 300', T1),
    ('梵溪档', '梵溪 ¥780 双早 + 飞猪返程 ¥964 + 餐饮 600 + 门票温泉 315 + 杂项 400', T2),
    ('典型（全季 + 飞猪返程）', '全季 ¥1526 + 飞猪返程 ¥964 + 餐饮 600 + 门票温泉 315 + 杂项 400', T3),
    ('上限（含 B 包车）', '全季/森活 ¥1561 + 返程 ¥1140 + 餐饮 800 + 门票温泉 400 + 杂项 500 + 包车 400', T4),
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
    ('r2', '民宿拍板（携程 / 飞猪对照价）',
     '携程：梵溪 ¥780 双早 / 一枕云 ¥531 / PERO品睿 ¥886 / 篱笆宿 ¥1187 / 森活野社 ¥1452 / 全季 ¥1526；飞猪对照 ¥940–1561',
     '12/31 前', '森活野社 12/31 0:00 免费退、梵溪 12/30 18:00 档更紧；全季、篱笆宿 1/1 当天可退', True),
    ('r3', '1/3 开关（A 温泉 / B 瑞丽 / C 近郊）',
     '按体感拍板；选 B 当晚约次日包车 ¥350–400/天（提前 1–2 天锁车）',
     '1/2 晚 21:00', '待定', True),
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
    ('梵溪花园（傣族古镇店）', '¥780 双早', '¥940 双早', '携程省 ¥160，全场最低；4.8 / 245，1/1 18:00 前免费取消'),
    ('一枕云·花园（大金塔店）', '¥531 无早', '—', '4.8 / 212，限时会员价；1/1 20:00 前免费取消'),
    ('PERO 品睿（广场·湖心岛）', '¥886 无早', '—', '4.8 / 1109，免费取消到入住当天 23:59'),
    ('篱笆宿（金塔店）', '¥1187 无早', '¥1177', '飞猪省 ¥10；1/1 18:00 前免费取消'),
    ('森活野社（木屋小院）', '¥1452 无早', '¥1560', '携程省 ¥108；12/31 0:00 前免费退，退改最紧'),
    ('全季（芒市广场店）', '¥1526 无早', '¥1561', '携程省 ¥35；1/1 12:00 前免费取消'),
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
  <p>2 人 · 3 晚 · 总预算 ¥5000 · 截至 2026-12-30 下午实查价 · 红标 = 待定</p>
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
    <div class="row tot"><span>对比总预算 ¥__BUDGET_TOTAL__</span><span>最省 ¥__T1__ / 梵溪 ¥__T2__ / 典型 ¥__T3__ 均在 ¥5000 内；上限档（含 B 包车）¥__T4__ 超出 ¥__OVER__</span></div>
  </div>
  <p class="small" style="margin:8px 0 0">已付仅去程机票 ¥1031；住宿、餐饮、门票、杂项为预留估算。若走飞猪 ¥40 机酒联订，需 1/29 前在飞猪订酒店。</p>
</div>

<div class="card" id="prep">
  <h2>准备事项表 <span class="small">勾选后自动记住（本机浏览器）</span></h2>
  <div class="progress-wrap">
    <div class="progress"><i id="barFill"></i></div>
    <span id="progressText">已完成 0 / 15</span>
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
  <h3>民宿价表（1 间 2 成人 3 晚，含税）</h3>
  <table>
    <thead><tr><th>民宿</th><th>携程</th><th>飞猪</th><th>结论 / 备注</th></tr></thead>
    <tbody>
__HOUSING__
    </tbody>
  </table>
  <p class="small" style="margin:6px 0 0">携程价为 12/30 下午登录态；1/1–1/4 飞猪 Z 酒店 / 屿上 USUN / 梵诗酒店已无房；飞猪仅 4 家有对照价。</p>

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
    <li><b>三篇未具名民宿店名</b>：傣族古镇边花园庭院、芒晃村小木屋、宝藏民宿正文未写店名，未能确证在售店。</li>
    <li><b>点评营业时间 / 门牌</b>：云游畅骑营业时间、浪浪家各分店门牌被验证码拦截，以到店或电话为准。</li>
    <li><b>法帕私汤元旦价</b>：包间 ¥198/3h 为近期价，2027 元旦当日价待电话确认。</li>
    <li><b>住宿实评缺口</b>：四家可订住宿的冬季制热 / 热水 / 隔音无实评，下单页或电话确认。</li>
  </ul>
</div>

<a class="next" href="index.html">← 回第 1 页 · 攻略（互动地图 + 行程步骤）</a>
</main>
<footer>跨年芒市 · 两人总略 · 预算与准备 · 2026-12-30 更新 v3.0 · 不含个人姓名、证件、订单号与家庭地址</footer>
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
    return html


def main():
    html = render_page()
    open(OUT, 'w', encoding='utf-8').write(html)
    print('pending.html bytes:', os.path.getsize(OUT), 'totals:', T1, T2, T3, T4)


if __name__ == '__main__':
    main()
