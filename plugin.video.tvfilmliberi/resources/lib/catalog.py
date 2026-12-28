# -*- coding: utf-8 -*-
"""Catalogo delle uscite recenti e scansione dei provider TMDB/JustWatch."""
import json
import os
import time
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta

from . import sources as S

DAYS = 90
PAGES_PER_PROVIDER = 2
KINDS = 'flatrate|free|ads|rent|buy'


def region_code(value):
    value = (value or 'IT').strip().upper()
    return value if len(value) == 2 and value.isascii() and value.isalpha() else 'IT'


def recent_params(region='IT', days=DAYS, today=None):
    today = today or date.today()
    return {'region': region_code(region), 'include_adult': 'false',
            'release_date.gte': (today - timedelta(days=days)).isoformat(),
            'release_date.lte': today.isoformat(), 'sort_by': 'primary_release_date.desc'}


FIRST_YEAR = 1888


def valid_year(value, today=None):
    """Anno intero di uscita, dal cinema delle origini a oggi."""
    today = today or date.today()
    value = str(value).strip()
    if not (len(value) == 4 and value.isascii() and value.isdigit()):
        raise ValueError('Anno non valido')
    year = int(value)
    if not FIRST_YEAR <= year <= today.year:
        raise ValueError('Anno fuori intervallo')
    return year


def year_params(year, genre=None, available=False, region='IT', today=None):
    today = today or date.today()
    year = valid_year(year, today)
    params = {'primary_release_year': year, 'include_adult': 'false',
              'primary_release_date.lte': min(today, date(year, 12, 31)).isoformat(),
              'sort_by': 'primary_release_date.desc'}
    if genre:
        params['with_genres'] = str(genre)
    if available:
        params.update({'watch_region': region_code(region),
                       'with_watch_monetization_types': KINDS})
    return params


def year_movies(items, year, today=None):
    year = valid_year(year, today)
    return [m for m in unique_movies(items, today) if m['release_date'][:4] == str(year)]


def providers(key, region='IT'):
    data = S.tmdb('/watch/providers/movie', key, {'watch_region': region_code(region)}, ttl=0, strict=True)
    found = {}
    for p in data['results']:
        if p.get('provider_id') and p.get('provider_name'):
            found[int(p['provider_id'])] = p
    return sorted(found.values(), key=lambda p: p['provider_name'].casefold())


def unique_movies(items, today=None):
    cutoff = (today or date.today()).isoformat()
    out = {}
    for m in items:
        if not isinstance(m, dict) or m.get('adult') or not m.get('id') or not (m.get('title') or m.get('original_title')):
            continue
        dt = m.get('release_date') or ''
        try:
            date.fromisoformat(dt)
        except (ValueError, TypeError):
            continue
        if dt > cutoff:
            continue
        ident = int(m['id'])
        if ident not in out:
            out[ident] = dict(m)
        else:
            old = out[ident]
            for k, v in m.items():
                if v and not old.get(k):
                    old[k] = v
            old['_providers'] = sorted(set(old.get('_providers', []) + m.get('_providers', [])))
    return sorted(out.values(), key=lambda m: (m['release_date'], m['id']), reverse=True)


def path(profile, region):
    return os.path.join(profile, 'catalogo_' + region_code(region) + '.json')


def read(profile, region):
    try:
        with open(path(profile, region), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(profile, region, result):
    os.makedirs(profile, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=profile, prefix='catalog_', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False)
        os.replace(tmp, path(profile, region))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def scan(profile, key, region='IT', progress=None):
    region = region_code(region)
    os.makedirs(profile, exist_ok=True)
    lock = path(profile, region) + '.lock'
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
    except FileExistsError:
        # Non avviare scansioni concorrenti; recupera un lock rimasto dopo un arresto.
        if time.time() - os.path.getmtime(lock) > 3600:
            try:
                os.unlink(lock)
            except OSError:
                pass
        return None
    try:
        return _scan(profile, key, region, progress)
    finally:
        try:
            os.unlink(lock)
        except OSError:
            pass


def _scan(profile, key, region, progress):
    start = time.time()
    pool = providers(key, region)
    if not pool:
        raise ValueError('Elenco piattaforme vuoto')
    base = recent_params(region)
    base.update({'watch_region': region, 'with_watch_monetization_types': KINDS})

    def one(p):
        pid = int(p['provider_id'])
        q = dict(base, with_watch_providers=str(pid), page=1)
        movies = []
        total = 0
        ok = True
        pages = 0
        try:
            for page in range(1, PAGES_PER_PROVIDER + 1):
                q['page'] = page
                d = S.tmdb('/discover/movie', key, q, ttl=0, strict=True)
                total = int(d['total_results'])
                for m in d['results']:
                    m = dict(m, _providers=[pid])
                    movies.append(m)
                pages += 1
                if page >= int(d['total_pages']):
                    break
        except Exception:
            ok = False
        return {'id': pid, 'name': p['provider_name'], 'ok': ok, 'pages': pages,
                'total': total, 'loaded': len(movies)}, movies

    reports, rows = [], []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = [ex.submit(one, p) for p in pool]
        for i, future in enumerate(as_completed(futures), 1):
            report, movies = future.result()
            reports.append(report)
            rows.extend(movies)
            if progress and progress(int(i * 100 / len(pool)), report['name']):
                for f in futures:
                    f.cancel()
                return None
    result = {'time': start, 'region': region, 'days': DAYS, 'providers': pool,
              'reports': sorted(reports, key=lambda r: r['name'].casefold()),
              'movies': unique_movies(rows), 'failed': sum(not r['ok'] for r in reports)}
    if result['failed'] == len(pool):
        raise RuntimeError('Nessuna piattaforma raggiungibile')
    save(profile, region, result)
    return result


def request(profile):
    os.makedirs(profile, exist_ok=True)
    with open(os.path.join(profile, 'catalog_refresh'), 'w', encoding='utf-8') as f:
        f.write(str(time.time()))


def search(key, query, region='IT', limit=5, year=None):
    rows = []
    total = 0
    pages = 0
    max_pages = 1
    params = {'query': query, 'region': region_code(region), 'include_adult': 'false'}
    if year is not None:
        params.pop('region')
        params['primary_release_year'] = valid_year(year)
    for page in range(1, limit + 1):
        d = S.tmdb('/search/movie', key, dict(params, page=page), ttl=0, strict=True)
        total = int(d['total_results'])
        max_pages = int(d['total_pages'])
        rows.extend(d['results'])
        pages += 1
        if page >= max_pages:
            break
    movies = year_movies(rows, year) if year is not None else unique_movies(rows)
    return movies, total, pages < max_pages
