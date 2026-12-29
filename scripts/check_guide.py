"""Audit a marked Markdown draft against a separately prepared coverage list."""
import base64, io, json, re, sys
from pathlib import Path
from urllib.parse import unquote
from PIL import Image

md, manifest = map(Path, sys.argv[1:])
text = md.read_text(encoding="utf-8-sig")
items = json.loads(manifest.read_text(encoding="utf-8-sig"))
ids = [i["id"] for i in items]
if not ids or len(set(ids)) != len(ids):
    sys.exit("Empty checklist or duplicate IDs")
parts = re.split(r"<!--\s*guide:([\w-]+)\s*-->", text)
sections = dict(zip(parts[1::2], parts[2::2]))
refs = dict(re.findall(r"^\[([^\]]+)\]:\s*(\S+)", text, re.M))
pattern = r"!\[[^\]]*\](?:\(([^)\s]+)\)|\[([^\]]+)\])"
issues = []
if len(sections) != len(parts)//2 or set(sections)-set(ids):
    issues.append("Repeated or unlisted markers")
museums = {i['id'] for i in items if i['type']=='museum'}
count = 0
for row in items:
    key = row['id']
    name = row['name']
    section = sections.get(key,'')
    problems = []
    if row['type']=='museum':
        works = [w for w in items if w.get('parent')==key and w['type']=='work']
        n = sum(bool(sections.get(w['id'],'').strip()) for w in works
                if w.get('status') not in ('代表作，仅供比较','明确不展'))
        goal = max(1,int(row['minWorks']))
        print(name, "marked works", n, "/", goal)
        if n < goal: problems.append("藏品不足")
    if row['type']=='work':
        if row.get('parent') not in museums: problems.append("缺所属馆")
        if row.get('status') not in ('到访日展出有据','当前在展，届时待核','馆藏，展出未核','代表作，仅供比较','明确不展'):
            problems.append("展出状态缺失或不规范")
    if not row.get('source') or not row.get('rights'): problems.append("缺资料或授权记录")
    body = re.split(r"^#{1,6}\s",section,flags=re.M)[0]
    clean = re.sub(r"^\[[^\]]+\]:.*|https?://\S+", "", re.sub(pattern,"",body),flags=re.M)
    minimum = 600 if row.get("core") else 300
    if row['type']=='work':
        minimum = 800 if row.get('status')=='到访日展出有据' else 500
    elif row.get("exterior"):
        minimum = 180
    minimum = row.get("minChars",minimum)
    if not section: problems.append("缺独立章节标记")
    elif len(re.findall(r'\w',clean)) < minimum: problems.append("讲解不足")
    valid = False
    for path,ref in re.findall(pattern,body):
        path = path or refs.get(ref,'')
        try:
            if path.startswith('data:image/'):
                src = io.BytesIO(base64.b64decode(path.split(',',1)[1],validate=True))
            else:
                local = Path(unquote(path))
                if local.is_absolute() or '..' in local.parts or '://' in path:
                    raise ValueError()
                src = md.parent / local
            with Image.open(src) as im:
                im.load()
                if max(im.size)<1600: print(name,"需检查分辨率",im.size)
            valid = True
        except (OSError,ValueError,IndexError):
            problems.append("图片无法离线读取")
    if not valid: problems.append("缺有效图片")
    count += int(valid)
    if problems: issues.append(name+'　'+'、'.join(problems))
print("MD image references",len(re.findall(pattern,text)),"covered",count,"/",len(ids))
for item in issues: print(item)
sys.exit(int(bool(issues)))
