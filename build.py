#!/usr/bin/env python3
"""Crea gli zip degli addon e i file addons.xml / addons.xml.md5 del repository."""
import os, re, zipfile, hashlib, shutil
ROOT = os.path.dirname(os.path.abspath(__file__))
ADDONS = ['plugin.video.tvfilmliberi', 'repository.tvfilmliberi']
OUT = os.path.join(ROOT, 'repo')
SKIP = ('__pycache__', '.pyc', '.git')

def version(path):
    x = open(os.path.join(path, 'addon.xml'), encoding='utf-8').read()
    return re.search(r'<addon[^>]+version="([^"]+)"', x).group(1), x

if os.path.isdir(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
xmls = []
for a in ADDONS:
    src = os.path.join(ROOT, a); ver, xml = version(src)
    dst = os.path.join(OUT, a); os.makedirs(dst)
    zp = os.path.join(dst, '%s-%s.zip' % (a, ver))
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, _, files in os.walk(src):
            if any(s in d for s in SKIP): continue
            for f in files:
                if f.endswith(SKIP): continue
                full = os.path.join(d, f)
                z.write(full, os.path.join(a, os.path.relpath(full, src)))
    for f in ('icon.png', 'fanart.jpg'):
        if os.path.exists(os.path.join(src, f)): shutil.copy(os.path.join(src, f), dst)
    xmls.append(re.sub(r'<\?xml[^>]*\?>', '', xml).strip())
    print('creato', os.path.relpath(zp, ROOT))
addons_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + '\n'.join(xmls) + '\n</addons>\n'
open(os.path.join(OUT, 'addons.xml'), 'w', encoding='utf-8').write(addons_xml)
open(os.path.join(OUT, 'addons.xml.md5'), 'w').write(hashlib.md5(addons_xml.encode('utf-8')).hexdigest())
# zip del repository anche nella radice, per l'installazione da Kodi
rv, _ = version(os.path.join(ROOT, 'repository.tvfilmliberi'))
shutil.copy(os.path.join(OUT, 'repository.tvfilmliberi', 'repository.tvfilmliberi-%s.zip' % rv), os.path.join(ROOT, 'repository.tvfilmliberi.zip'))
print('ok')
