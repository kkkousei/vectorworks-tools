# 図枠の見出し「Plan Name」の右で、邸名に上書きされてしまった文字を元に戻す
# 原因：2026-12-18 までの ai/zuwaku.py が、見出しの右隣の文字を邸名で書き換えていた。
# 元の文字は、同じ図枠の「Director」の右隣の文字で見分ける（図枠の記録.txt の並びから）。
# 見分けられない所は触らず、数を知らせる。
import vs, re

SYM_PLAN = '邸名'
MOTO = {'Date.': 'S = 1 : 50', '分電盤': '凡例', 'S = 1 : 30': 'Drawing Name'}
PAT_TEI = re.compile(r'\S+様?邸')

texts = []   # (h, 文字, 親, 左, 上, 右, 下)


def _cb(h):
    s = (vs.GetText(h) or '').strip()
    (x1, y1), (x2, y2) = vs.GetBBox(h)
    texts.append((h, s, vs.GetParent(h), min(x1, x2), max(y1, y2), max(x1, x2), min(y1, y2)))


def _label(s):
    return s.lower().rstrip('.:： ')


def _right(t):
    """見出し t の右、同じ高さで一番近い文字（zuwaku.py が書き換えたときと同じ選び方）"""
    h, s, p, x1, y1, x2, y2 = t
    best = None
    for u in texts:
        if u[2] != p or u[0] == h or u[3] <= x2 or _label(u[1]) in ('plan name', 'designer', 'director'):
            continue
        if abs((u[4] + u[6]) / 2 - (y1 + y2) / 2) > max(y1 - y2, u[4] - u[6]) * 0.6:
            continue
        if best is None or u[3] < best[3]:
            best = u
    return best


if not vs.GetObject(SYM_PLAN):
    vs.AlrtDialog('シンボル「邸名」がない図面なので、何もしませんでした。')
else:
    vs.ForEachObject(_cb, "(INSYMBOL & INVIEWPORT & (T=TEXT))")
    todo, skip = [], 0
    for t in texts:
        if _label(t[1]) != 'plan name':
            continue
        r = _right(t)
        if r is None or not PAT_TEI.fullmatch(r[1]):
            continue
        # 同じ親の中に図枠が2つ以上あるときは、一番近い Director を使う
        ds = [d for d in texts if d[2] == t[2] and _label(d[1]) == 'director']
        ds.sort(key=lambda d: (d[3] - t[3]) ** 2 + (d[4] - t[4]) ** 2)
        dr = _right(ds[0]) if ds else None
        moto = MOTO.get(dr[1]) if dr else None
        if moto:
            todo.append((r[0], moto))
        else:
            skip += 1
    for h, moto in todo:
        vs.SetText(h, moto)
        vs.ResetObject(h)
    lines = [str(len(todo)) + 'か所を元に戻しました。']
    for m in MOTO.values():
        c = sum(1 for _, x in todo if x == m)
        if c:
            lines.append(m + '：' + str(c) + 'か所')
    if skip:
        lines.append('見分けられず、そのままにした所：' + str(skip) + 'か所')
    vs.AlrtDialog('\n'.join(lines))
