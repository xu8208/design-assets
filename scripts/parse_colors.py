import json, re, sys
from pathlib import Path

CMYK = re.compile(r'\b(\d{1,3}-\d{1,3}-\d{1,3}-\d{1,3})\b')
RGB  = re.compile(r'\b(\d{1,3}-\d{1,3}-\d{1,3})\b(?!-\d)')

def parse_file(path):
    items = json.loads(Path(path).read_text())
    cmyks, rgbs = [], []
    for it in items:
        t = it['text']
        for m in CMYK.finditer(t):
            cmyks.append({'v':m.group(0), 'x':it['x']+m.start()*0.006, 'y':it['y']})
        rest = CMYK.sub('X'*20, t)  # 等长替换保持位置
        for m in RGB.finditer(rest):
            rgbs.append({'v':m.group(0), 'x':it['x']+m.start()*0.006, 'y':it['y']})
    def rows_of(arr, tol=0.008):
        arr = sorted(arr, key=lambda a:-a['y'])
        rows=[]
        for a in arr:
            if rows and abs(rows[-1][0]['y']-a['y'])<=tol: rows[-1].append(a)
            else: rows.append([a])
        return [sorted(r,key=lambda x:x['x']) for r in rows]
    crows, rrows = rows_of(cmyks), rows_of(rgbs)
    # 主题色：最上方的独立 CMYK/RGB（y>0.75）
    theme=None
    if crows and rrows and crows[0][0]['y']>0.75:
        theme = {'cmyk':crows[0][0]['v'], 'rgb':rrows[0][0]['v']}
        crows=crows[1:]; rrows=rrows[1:]
    # 配色行：CMYK行与其下方最近的RGB行配对
    pairs=[]
    for cr in crows:
        # 找 y 略低于 cr 的 RGB 行（差 0.005~0.02）
        best=min(rrows, key=lambda rr: abs((cr[0]['y']-rr[0]['y'])-0.010)) if rrows else []
        if best and 0.003 <= cr[0]['y']-best[0]['y'] <= 0.022:
            for c,r in zip(cr,best):
                pairs.append({'cmyk':c['v'],'rgb':r['v'],'y':round(c['y'],3)})
            rrows.remove(best)
        else:
            # 该行只有CMYK无RGB：记录待核对
            for c in cr: pairs.append({'cmyk':c['v'],'rgb':None,'y':round(c['y'],3)})
    return theme, pairs, len(cmyks), len(rgbs)

if __name__=='__main__':
    theme,pairs,nc,nr = parse_file(sys.argv[1])
    print(f'{Path(sys.argv[1]).stem}: CMYK {nc} / RGB {nr}')
    print('主题色:', theme)
    print('配色对:', len(pairs))
    for p in pairs[:15]: print(' ', p['cmyk'], p['rgb'])
