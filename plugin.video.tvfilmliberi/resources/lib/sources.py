# -*- coding: utf-8 -*-
"""Fonti legali: elenchi pubblici di canali gratuiti, Internet Archive, TMDB."""
from . import net, m3u

# ---------------------------------------------------------------- TV
IPTV = 'https://iptv-org.github.io/iptv'
IPTV_API = 'https://iptv-org.github.io/api'
FREETV = 'https://raw.githubusercontent.com/Free-TV/IPTV/master/playlist.m3u8'

# Elenchi italiani usati per "TV Italia"
ITALIA_LISTS = [
    ('iptv-org', IPTV + '/countries/it.m3u'),
    ('iptv-org', IPTV + '/languages/ita.m3u'),
    ('iptv-org', IPTV + '/countries/sm.m3u'),   # San Marino RTV
    ('iptv-org', IPTV + '/countries/va.m3u'),   # Vaticano
]

CATEGORIE_IT = {
    'animation': 'Animazione', 'auto': 'Motori', 'business': 'Economia', 'classic': 'Classici', 'comedy': 'Comicità',
    'cooking': 'Cucina', 'culture': 'Cultura', 'documentary': 'Documentari', 'education': 'Istruzione',
    'entertainment': 'Intrattenimento', 'family': 'Famiglia', 'general': 'Generalisti', 'kids': 'Bambini',
    'legislative': 'Istituzionali', 'lifestyle': 'Stile di vita', 'movies': 'Film', 'music': 'Musica',
    'news': 'Notizie', 'outdoor': 'Natura e avventura', 'relax': 'Relax', 'religious': 'Religione',
    'series': 'Serie TV', 'science': 'Scienza', 'shop': 'Televendite', 'sports': 'Sport', 'travel': 'Viaggi',
    'weather': 'Meteo', 'public': 'Servizio pubblico', 'interactive': 'Interattivi',
}


def _load(url, source, ttl):
    try:
        return m3u.parse(net.fetch(url, ttl=ttl), source)
    except Exception:
        return []


def merge(lists):
    """Unisce elenchi eliminando i doppioni; tiene gli URL alternativi come riserva."""
    out, seen = [], {}
    for chans in lists:
        for c in chans:
            k = m3u.key(c['name']) or c['url']
            if k in seen:
                alt = seen[k].setdefault('alts', [])
                if c['url'] != seen[k]['url'] and c['url'] not in alt:
                    alt.append(c['url'])
                if not seen[k]['logo'] and c['logo']:
                    seen[k]['logo'] = c['logo']
                continue
            seen[k] = c
            out.append(c)
    return out


def italia(cfg):
    ttl = cfg['ttl']
    lists = []
    if cfg['freetv']:
        ft = [c for c in _load(FREETV, 'Free-TV', ttl) if c['group'].lower() in ('italy', 'italia')]
        for c in ft:
            c['group'] = 'Nazionali'
        lists.append(ft)
    if cfg['iptvorg']:
        for src, url in ITALIA_LISTS:
            lists.append(_load(url, src, ttl))
    return merge(lists)


def countries(ttl):
    return net.fetch_json(IPTV_API + '/countries.json', ttl=ttl * 4)


def country(code, cfg):
    lists = []
    if cfg['iptvorg']:
        lists.append(_load('%s/countries/%s.m3u' % (IPTV, code.lower()), 'iptv-org', cfg['ttl']))
    if cfg['freetv']:
        lists.append([c for c in _load(FREETV, 'Free-TV', cfg['ttl']) if c.get('country', '').upper() == code.upper()])
    return merge(lists)


def categories(ttl):
    cats = net.fetch_json(IPTV_API + '/categories.json', ttl=ttl * 4)
    return sorted([(c['id'], CATEGORIE_IT.get(c['id'], c['name'])) for c in cats], key=lambda x: x[1])


def category(cid, cfg):
    return _load('%s/categories/%s.m3u' % (IPTV, cid), 'iptv-org', cfg['ttl'])


def freetv_groups(cfg):
    chans = _load(FREETV, 'Free-TV', cfg['ttl'])
    groups = {}
    for c in chans:
        groups.setdefault(c['group'], []).append(c)
    return groups


def custom(urls, ttl):
    out = []
    for i, u in enumerate(urls):
        if u:
            out.append(('Mia lista %d' % (i + 1), _load(u, 'Personale', ttl)))
    return out


# ---------------------------------------------------------------- Internet Archive
IA_SEARCH = 'https://archive.org/advancedsearch.php'
IA_META = 'https://archive.org/metadata/'

# Solo opere dichiarate di pubblico dominio o con licenza Creative Commons,
# esclusi contenuti per adulti e copie caricate da YouTube.
LIBERI = (' AND licenseurl:(*publicdomain* OR *creativecommons*)'
          ' AND NOT identifier:(y-2-mate* OR y2mate* OR youtube-*)'
          ' AND NOT title:(y2mate OR nude OR stag OR fetish OR erotic OR porn OR xxx OR sex)'
          ' AND NOT subject:(nudity OR erotic OR adult OR porn OR sexploitation OR stag)')

# la ricerca libera resta dentro le raccolte curate di film di pubblico dominio
IA_SCOPE = (' AND collection:(feature_films OR film_noir OR SciFi_Horror OR silent_films OR classic_cartoons'
            ' OR prelinger OR short_films OR classic_tv OR animationandcartoons)')

# (titolo, query)
IA_COLLECTIONS = [(t, q + LIBERI) for t, q in [
    ('I più visti', 'collection:(feature_films) AND mediatype:(movies) AND year:[1890 TO 1977]'),
    ('Cinema italiano delle origini', 'mediatype:(movies) AND (language:(Italian OR ita OR italiano) OR subject:(italian OR italia OR italy)) AND year:[1896 TO 1935]'),
    ('Classici del cinema', 'collection:(feature_films) AND mediatype:(movies) AND year:[1930 TO 1965]'),
    ('Film noir', 'mediatype:(movies) AND (collection:(film_noir) OR subject:(\"film noir\" OR noir))'),
    ('Fantascienza e horror', 'collection:(SciFi_Horror) AND mediatype:(movies)'),
    ('Western', 'mediatype:(movies) AND collection:(feature_films) AND subject:(western) AND year:[1890 TO 1977]'),
    ('Commedie', 'collection:(feature_films) AND mediatype:(movies) AND subject:(comedy) AND year:[1890 TO 1977]'),
    ('Film muti', 'collection:(silent_films) AND mediatype:(movies)'),
    ('Cartoni animati classici', 'collection:(classic_cartoons) AND mediatype:(movies)'),
    ('Documentari e filmati storici', 'collection:(prelinger) AND mediatype:(movies)'),
    ('Cortometraggi', 'collection:(short_films) AND mediatype:(movies)'),
    ('Serie TV d\'epoca', 'collection:(classic_tv) AND mediatype:(movies)'),
    ('Film d\'animazione', 'collection:(animationandcartoons) AND mediatype:(movies)'),
    ('Avventura e azione', 'mediatype:(movies) AND collection:(feature_films) AND subject:(adventure OR action OR \"martial arts\")'),
]]

IA_SORTS = [('downloads desc', 'Più scaricati'), ('year desc', 'Più recenti'), ('titleSorter asc', 'Alfabetico'), ('avg_rating desc', 'Più votati')]


def ia_search(query, page=1, rows=40, sort='downloads desc'):
    params = [('q', query), ('rows', rows), ('page', page), ('output', 'json'), ('sort[]', sort)]
    for f in ('identifier', 'title', 'year', 'description', 'runtime', 'creator', 'downloads', 'avg_rating', 'subject', 'language'):
        params.append(('fl[]', f))
    from urllib.parse import urlencode
    d = net.fetch_json(IA_SEARCH + '?' + urlencode(params), ttl=6 * 3600)
    r = d.get('response', {})
    return r.get('docs', []), r.get('numFound', 0)


def ia_files(identifier, light=False):
    """Restituisce i file video riproducibili, ordinati per preferenza."""
    d = net.fetch_json(IA_META + identifier, ttl=24 * 3600)
    files = d.get('files', [])
    base = 'https://archive.org/download/%s/' % identifier
    vids = []
    for f in files:
        n = f.get('name', '')
        if not n.lower().endswith(('.mp4', '.m4v', '.mkv', '.ogv', '.avi', '.mpeg', '.mpg', '.webm')):
            continue
        fmt = f.get('format', '')
        score = 0
        if 'h.264' in fmt.lower() and 'ia' not in fmt.lower():
            score = 100
        elif fmt.lower().startswith('mpeg4') or n.endswith('.mp4'):
            score = 80
        if '512kb' in n.lower():
            score = 60 if not light else 120
        if n.endswith('.ogv'):
            score = 30
        vids.append({'name': n, 'url': base + quote_path(n), 'score': score, 'size': int(f.get('size', 0) or 0), 'length': f.get('length', '')})
    vids.sort(key=lambda v: (-v['score'], v['name']))
    meta = d.get('metadata', {})
    return vids, meta


def quote_path(p):
    from urllib.parse import quote
    return quote(p)


def ia_thumb(identifier):
    return 'https://archive.org/services/img/' + identifier


# ---------------------------------------------------------------- TMDB
TMDB = 'https://api.themoviedb.org/3'
TMDB_IMG = 'https://image.tmdb.org/t/p/'


def tmdb(path, key, params=None, ttl=6 * 3600, strict=False):
    p = {'language': 'it-IT'}
    p.update(params or {})
    headers = None
    if len(key) > 40:   # token di lettura v4
        headers = {'Authorization': 'Bearer ' + key}
    else:
        p['api_key'] = key
    return net.fetch_json(TMDB + path, ttl=ttl, params=p, headers=headers, stale=not strict)


TMDB_LISTS = [
    ('Di tendenza oggi', '/trending/movie/day', {}),
    ('Di tendenza questa settimana', '/trending/movie/week', {}),
    ('Ora al cinema', '/movie/now_playing', {'region': 'IT'}),
    ('Prossimamente', '/movie/upcoming', {'region': 'IT'}),
    ('Più popolari', '/movie/popular', {}),
    ('Più votati di sempre', '/movie/top_rated', {}),
    ('Cinema italiano', '/discover/movie', {'with_origin_country': 'IT', 'sort_by': 'popularity.desc'}),
    ('Gratis con pubblicità in Italia', '/discover/movie', {'watch_region': 'IT', 'with_watch_monetization_types': 'free|ads', 'sort_by': 'popularity.desc'}),
    ('Su Netflix', '/discover/movie', {'watch_region': 'IT', 'with_watch_providers': '8', 'sort_by': 'popularity.desc'}),
    ('Su Prime Video', '/discover/movie', {'watch_region': 'IT', 'with_watch_providers': '119', 'sort_by': 'popularity.desc'}),
    ('Su Disney+', '/discover/movie', {'watch_region': 'IT', 'with_watch_providers': '337', 'sort_by': 'popularity.desc'}),
    ('Su RaiPlay', '/discover/movie', {'watch_region': 'IT', 'with_watch_providers': '222', 'sort_by': 'popularity.desc'}),
]


def ia_count(query):
    """Numero totale di film in una raccolta (senza scaricare l'elenco)."""
    from urllib.parse import urlencode
    d = net.fetch_json(IA_SEARCH + '?' + urlencode([('q', query), ('rows', 0), ('output', 'json')]), ttl=0)
    return [], d.get('response', {}).get('numFound', 0)


def ia_recent(query, since_iso, rows=60):
    """Film aggiunti dopo since_iso (formato 2026-12-28T00:00:00Z)."""
    from urllib.parse import urlencode
    q = '(%s) AND addeddate:[%s TO null]' % (query, since_iso)
    params = [('q', q), ('rows', rows), ('output', 'json'), ('sort[]', 'addeddate desc')]
    for f in ('identifier', 'title', 'year', 'description', 'addeddate', 'avg_rating'):
        params.append(('fl[]', f))
    d = net.fetch_json(IA_SEARCH + '?' + urlencode(params), ttl=0)
    r = d.get('response', {})
    return r.get('docs', []), r.get('numFound', 0)
