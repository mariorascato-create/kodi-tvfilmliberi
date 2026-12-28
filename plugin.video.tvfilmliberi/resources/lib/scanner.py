# -*- coding: utf-8 -*-
"""Scansione delle fonti: conta canali e film disponibili e trova le novità
rispetto alla scansione precedente."""
import os, json, time, hashlib
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor

from . import net, m3u, sources as S

MAX_NEW = 400


def _h(s):
    return hashlib.md5(s.encode('utf-8')).hexdigest()[:12]


def _load(path, default):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def _save(path, data):
    d = os.path.dirname(path)
    if not os.path.isdir(d):
        os.makedirs(d)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def tv_sources(cfg, custom_urls):
    """Elenco (nome fonte, url) di tutte le liste TV da scansionare."""
    out = []
    if cfg['iptvorg']:
        out += [('iptv-org Italia', S.IPTV + '/countries/it.m3u'),
                ('iptv-org lingua italiana', S.IPTV + '/languages/ita.m3u'),
                ('iptv-org San Marino', S.IPTV + '/countries/sm.m3u'),
                ('iptv-org Vaticano', S.IPTV + '/countries/va.m3u'),
                ('iptv-org mondo', S.IPTV + '/index.m3u')]
    if cfg['freetv']:
        out.append(('Free-TV', S.FREETV))
    for i, u in enumerate(custom_urls):
        if u:
            out.append(('Mia lista %d' % (i + 1), u))
    return out


def scan(profile, cfg, custom_urls, progress=None):
    """Esegue la scansione completa. progress(percentuale, testo) -> True per annullare."""
    state_f = os.path.join(profile, 'scansione.json')
    new_f = os.path.join(profile, 'novita.json')
    prev = _load(state_f, {})
    prev_tv = set(prev.get('tv', []))
    first = not prev_tv
    last_time = prev.get('time')
    started = time.time()
    report = {'time': started, 'tv_sources': [], 'ia_sources': [], 'first': first}

    def step(p, t):
        return progress(p, t) if progress else False

    # ---------------------------------------------------------- TV
    srcs = tv_sources(cfg, custom_urls)
    tv_all, tv_keys = {}, set()
    for n, (name, url) in enumerate(srcs):
        if step(int(n * 45 / max(1, len(srcs))), 'Scansione TV: %s' % name):
            return None
        try:
            chans = m3u.parse(net.fetch(url, ttl=0), name)
            ok = True
        except Exception:
            chans, ok = [], False
        nuovi = 0
        for c in chans:
            k = _h(m3u.key(c['name']) + '|' + c['url'])
            if k not in tv_keys:
                tv_keys.add(k)
                if k not in prev_tv:
                    nuovi += 1
                    tv_all.setdefault(k, c)
        report['tv_sources'].append({'name': name, 'count': len(chans), 'new': 0 if first else nuovi, 'ok': ok})
    new_channels = [] if first else list(tv_all.values())[:MAX_NEW]

    # ---------------------------------------------------------- Internet Archive
    since = datetime.fromtimestamp(last_time, timezone.utc) if last_time else datetime.now(timezone.utc) - timedelta(days=7)
    since_s = since.strftime('%Y-%m-%dT%H:%M:%SZ')
    ia_new, ia_total, ia_new_total = [], 0, 0
    cols = S.IA_COLLECTIONS
    seen = set()

    def one(i):
        title, q = cols[i]
        try:
            _, total = S.ia_count(q)
            docs, n_new = S.ia_recent(q, since_s)
            return i, title, total, n_new, docs, True
        except Exception:
            return i, title, 0, 0, [], False

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(one, i) for i in range(len(cols))]
        for n, f in enumerate(futs):
            i, title, total, n_new, docs, ok = f.result()
            if step(45 + int((n + 1) * 50 / len(cols)), 'Scansione film: %s' % title):
                return None
            ia_total += total
            ia_new_total += n_new
            report['ia_sources'].append({'name': title, 'count': total, 'new': n_new, 'ok': ok, 'c': i})
            for d in docs:
                if d['identifier'] not in seen:
                    seen.add(d['identifier'])
                    d['_col'] = title
                    ia_new.append(d)

    report.update({
        'tv_total': sum(s['count'] for s in report['tv_sources']),
        'tv_distinct': len(tv_keys),
        'tv_new': len(new_channels),
        'ia_total': ia_total,
        'ia_new': len(ia_new),
        'ia_since': since_s,
        'duration': round(time.time() - started, 1),
    })
    _save(state_f, {'time': started, 'tv': list(tv_keys), 'report': report})
    old_new = _load(new_f, {})
    _save(new_f, {
        'time': started,
        # se non ci sono novità, si mantengono quelle della scansione precedente
        'channels': new_channels or old_new.get('channels', []),
        'films': ia_new[:MAX_NEW] or old_new.get('films', []),
    })
    step(100, 'Scansione completata')
    return report


def last_report(profile):
    return _load(os.path.join(profile, 'scansione.json'), {}).get('report')


def novita(profile):
    return _load(os.path.join(profile, 'novita.json'), {'channels': [], 'films': []})


def fmt(n):
    return '{:,}'.format(int(n)).replace(',', '.')


def summary(r):
    if not r:
        return 'Nessuna scansione ancora eseguita'
    if r.get('first'):
        return 'Trovati %s canali TV e %s film · %s film nuovi questa settimana' % (fmt(r['tv_distinct']), fmt(r['ia_total']), fmt(r['ia_new']))
    return 'Trovati %s canali (%s nuovi) e %s film (%s nuovi)' % (fmt(r['tv_distinct']), fmt(r['tv_new']), fmt(r['ia_total']), fmt(r['ia_new']))
