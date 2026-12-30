# -*- coding: utf-8 -*-
"""攻略站硬验收本地检查：JS 语法、零外链、无敏感信息、体积、标签平衡。
用法：python tools/check_site.py
"""
import os, re, subprocess, sys, tempfile
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
PAGES = ['index.html', 'pending.html']
VOID = {'meta', 'br', 'img', 'input', 'link', 'hr', 'source', 'area', 'base', 'col', 'embed', 'param', 'track', 'wbr'}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.tags = {}
        self.scripts = []
        self.in_script = False
        self.external = []
        self.imgs = []
        self.links = []
        self.cur = None

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        self.tags[tag] = self.tags.get(tag, 0) + 1
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))
        if tag == 'script':
            self.in_script = True
            self.cur = []
            if 'src' in d:
                self.external.append(('script src', d.get('src')))
        if tag == 'link':
            self.external.append(('link', d.get('href')))
        if tag == 'a':
            self.links.append(d.get('href', ''))
        if tag in ('img', 'image'):
            href = d.get('src') or d.get('href') or d.get('xlink:href') or ''
            self.imgs.append((tag, href[:40], len(href)))
            if not href.startswith('data:'):
                self.external.append((tag, href[:80]))
        for k in ('src', 'href'):
            v = d.get(k)
            if v and v.startswith('http') and tag not in ('a',):
                self.external.append((tag + ' ' + k, v[:80]))

    def handle_startendtag(self, tag, attrs):
        d = dict(attrs)
        self.tags[tag] = self.tags.get(tag, 0) + 1
        if tag in ('img', 'image'):
            href = d.get('src') or d.get('href') or d.get('xlink:href') or ''
            self.imgs.append((tag, href[:40], len(href)))
            if not href.startswith('data:'):
                self.external.append((tag, href[:80]))
        for k in ('src', 'href'):
            v = d.get(k)
            if v and v.startswith('http'):
                self.external.append((tag + ' ' + k, v[:80]))
        if tag == 'link':
            self.external.append(('link', d.get('href')))

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_script = False
            if self.cur is not None:
                self.scripts.append(''.join(self.cur))
                self.cur = None
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append('extra </%s> at %s' % (tag, self.getpos()[0]))
            return
        t, ln = self.stack.pop()
        if t != tag:
            self.errors.append('mismatch <%s>@%d closed by </%s>@%d' % (t, ln, tag, self.getpos()[0]))

    def handle_data(self, data):
        if self.in_script and self.cur is not None:
            self.cur.append(data)


def check_page(name):
    path = os.path.join(SITE, name)
    raw = open(path, encoding='utf-8').read()
    size = os.path.getsize(path)
    c = Checker()
    c.feed(raw)
    leftovers = [t for t, _ in c.stack]
    js = '\n;\n'.join(c.scripts)
    tf = os.path.join(tempfile.gettempdir(), name + '.inline.js')
    open(tf, 'w', encoding='utf-8').write(js)
    r = subprocess.run(['node', '--check', tf], capture_output=True, text=True)
    print('====', name, '====')
    print('size: %d bytes (%.1f KB) %s' % (size, size / 1024, 'OK' if size <= 2 * 1024 * 1024 else 'FAIL >2MB'))
    print('tags:', ' '.join('%s=%d' % kv for kv in sorted(c.tags.items()) if kv[0] in
          ('div', 'table', 'tr', 'td', 'th', 'p', 'span', 'ul', 'li', 'h2', 'h3', 'a', 'svg', 'g', 'script', 'style', 'image', 'circle', 'path', 'text', 'button')))
    print('tag balance:', 'OK' if (not leftovers and not c.errors) else 'FAIL leftovers=%s errors=%s' % (leftovers, c.errors))
    print('node --check:', r.returncode, (r.stderr or '').strip()[:300])
    print('scripts:', len(c.scripts), 'external:', c.external or 'none')
    bad_links = [h for h in c.links if not (h == 'index.html' or h == 'pending.html' or h.startswith('#'))]
    print('a href:', sorted(set(c.links)), 'bad:', bad_links or 'none')
    non_data = [i for i in c.imgs if not i[1].startswith('data:')]
    print('images:', [(i[0], i[1][:22], i[2]) for i in c.imgs], 'non-data:', non_data or 'none')
    # 敏感信息
    sens = {}
    for w in [''.join(map(chr,[0x5c0f,0x843d])), ''.join(map(chr,[0x8fea,0x8fea])), ''.join(map(chr,[0x817e,0x51b2])), 'MEIXIAOCAO', 'meixiaocao'] :
        if w in raw:
            sens[w] = raw.count(w)
    for label, pat in [('id18', r'\b[1-9]\d{5}(19\d{2}|20\d{2})\d{7}[\dXx]\b'),
                       ('phone', r'(?<!\d)1[3-9]\d{9}(?!\d)'),
                       ('ip', r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])'),
                       ('token', r'(?i)(cookie|token|password|passwd|secret)\s*[:=]')]:
        m = re.findall(pat, raw)
        if m:
            sens[label] = m[:5]
    # 允许 127.0.0.1? 不应有内网 IP；本页无 IP
    print('sensitive:', sens or 'none')
    ok = (size <= 2 * 1024 * 1024 and not leftovers and not c.errors and r.returncode == 0
          and not c.external and not bad_links and not non_data and not sens)
    return ok


def main():
    oks = [check_page(p) for p in PAGES]
    print('ALL OK' if all(oks) else 'HAS FAIL')
    sys.exit(0 if all(oks) else 1)


if __name__ == '__main__':
    main()
