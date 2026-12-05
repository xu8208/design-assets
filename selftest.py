import json
from pathlib import Path

BASE = Path(__file__).resolve().parent

errors = []

for f in ['catalog.md', 'README.md', 'patterns/metadata.json']:
    if not (BASE / f).exists():
        errors.append(f'缺文件: {f}')

rules = (BASE / 'README.md').read_text()
if 'catalog.md' not in rules:
    errors.append('协议没写"先读 catalog"')

cat = (BASE / 'catalog.md').read_text()
rows = [l for l in cat.split('\n') if l.startswith('| ') and '---' not in l and '编号' not in l]
rows = [r for r in rows if any(c.strip() for c in r.strip('|').split('|'))]
for row in rows:
    cells = [c.strip() for c in row.strip('|').split('|')]
    if len(cells) >= 4 and cells[3] and not (BASE / cells[3]).exists():
        errors.append(f'路径失效: {cells[0]} -> {cells[3]}')

meta = json.loads((BASE / 'patterns/metadata.json').read_text())
for dynasty, block in meta.items():
    if dynasty.startswith('_'):
        continue
    for p in block.get('patterns', []):
        img = BASE / 'patterns' / p['image']
        if not img.exists():
            errors.append(f'图样缺失: {p["id"]} -> {p["image"]}')

if errors:
    print('FAIL')
    for e in errors:
        print(' -', e)
    raise SystemExit(1)

print(f'PASS: 索引 {len(rows)} 条, 图样元数据正常')
