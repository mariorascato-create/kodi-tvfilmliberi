# -*- coding: utf-8 -*-
"""TV e Film Liberi - addon Kodi per canali TV gratuiti e film legali."""
import sys, os, json, time
from urllib.parse import urlencode, parse_qsl
from concurrent.futures import ThreadPoolExecutor, as_completed

import xbmc, xbmcgui, xbmcplugin, xbmcaddon, xbmcvfs

from resources.lib import net, m3u, sources as S, scanner, updater, catalog

ADDON = xbmcaddon.Addon()
NAME = ADDON.getAddonInfo('name')
PATH = ADDON.getAddonInfo('path')
PROFILE = xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))
ICON = os.path.join(PATH, 'icon.png')
FANART = os.path.join(PATH, 'fanart.jpg')
MEDIA = os.path.join(PATH, 'resources', 'media')
BASE = sys.argv[0]
HANDLE = int(sys.argv[1]) if len(sys.argv) > 1 else -1
ARGS = dict(parse_qsl(sys.argv[2][1:])) if len(sys.argv) > 2 and sys.argv[2] else {}

net.set_cache_dir(os.path.join(PROFILE, 'cache'))
FAV_FILE = os.path.join(PROFILE, 'preferiti.json')
ALIVE_FILE = os.path.join(PROFILE, 'canali_verificati.json')

# Canali YouTube ufficiali che pubblicano anime e cartoni gratis e legalmente
ANIME_YT = [
    ('Yamato Animation', 'UCGnfdmnKSsoxXmRsycmHj0g', 'Episodi completi di anime classici in italiano'),
    ('DYNIT Channel', 'UCQANEcuCCpkx3zBgRnUiO4g', 'Anime ufficiali, anteprime ed episodi'),
    ('Rai Kids', 'UCsxulxCRs_jMm-3TpnbsbNQ', 'Cartoni animati della Rai'),
    ('Gundam Channel', 'UCejtUitnpnf8Be-v5NuDSLw', 'Serie Gundam complete, sottotitoli multilingua'),
    ('Muse Asia', 'UCGbshtvS9t-8CW11W7TooQg', 'Anime ufficiali con sottotitoli'),
    ('Toei Animation', 'UCQYYekTKCb1y12sas08T6gQ', 'Canale ufficiale Toei'),
]


# ============================================================ utilità
def s(id_):
    return ADDON.getSetting(id_)


def sb(id_):
    return ADDON.getSetting(id_) == 'true'


def cfg():
    try:
        ttl = int(float(s('cache_hours') or 6)) * 3600
    except ValueError:
        ttl = 6 * 3600
    return {'iptvorg': sb('src_iptvorg'), 'freetv': sb('src_freetv'), 'ttl': ttl}


def url(**kw):
    return BASE + '?' + urlencode(kw)


def info(label):
    li = xbmcgui.ListItem('[COLOR FF5CC28A]%s[/COLOR]' % label)
    li.setArt({'icon': icon('search'), 'thumb': icon('search')})
    xbmcplugin.addDirectoryItem(HANDLE, url(action='noop'), li, False)


def noop():
    pass


def notify(msg, t=4000):
    xbmcgui.Dialog().notification(NAME, msg, ICON, t)


def load_json(path, default):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    d = os.path.dirname(path)
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)


def icon(name):
    p = os.path.join(MEDIA, name + '.png')
    return p if os.path.exists(p) else ICON


def folder(label, action, thumb=None, plot='', ctx=None, **kw):
    li = xbmcgui.ListItem(label)
    th = thumb or ICON
    li.setArt({'thumb': th, 'icon': th, 'poster': th, 'fanart': FANART})
    if plot:
        li.setInfo('video', {'plot': plot})
    if ctx:
        li.addContextMenuItems(ctx)
    xbmcplugin.addDirectoryItem(HANDLE, url(action=action, **kw), li, True)


def end(content='', sort=False, cache=True):
    if content:
        xbmcplugin.setContent(HANDLE, content)
    if sort:
        xbmcplugin.addSortMethod(HANDLE, xbmcplugin.SORT_METHOD_LABEL)
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=cache)


def fav_ctx(label, action, thumb, folder_=False, **kw):
    item = {'label': label, 'url': url(action=action, **kw), 'thumb': thumb or '', 'folder': folder_}
    return ('Aggiungi ai preferiti', 'RunPlugin(%s)' % url(action='fav_add', item=json.dumps(item)))


# ============================================================ menu principale
def ensure_latest():
    """Prima di mostrare il menu controlla che sia installata l'ultima versione."""
    if s('auto_update') == 'false':
        return
    stamp = os.path.join(PROFILE, 'ultimo_controllo')
    try:
        if time.time() - os.path.getmtime(stamp) < 120:
            return
    except OSError:
        pass
    save_json(stamp, time.time())
    new = updater.update_if_needed()
    if new:
        notify('Aggiornato alla versione %s' % new)
        xbmc.sleep(800)
        xbmc.executebuiltin('Container.Refresh')


def root():
    ensure_latest()
    if s('tmdb_key').strip():
        catalog.request(PROFILE)
    rep = scanner.last_report(PROFILE)
    nov = scanner.novita(PROFILE)
    when = time.strftime('%d/%m %H:%M', time.localtime(rep['time'])) if rep else ''
    head = '[COLOR FF5CC28A][B]Novità e scansione[/B][/COLOR]'
    if rep:
        head += '  [COLOR FF8B9A99]%s · %s[/COLOR]' % (scanner.summary(rep), when)
    else:
        head += '  [COLOR FF8B9A99]avvia la prima scansione[/COLOR]'
    folder(head, 'news_menu', icon('search'), 'Scansiona tutte le fonti e mostra quanti canali e film sono disponibili e quali sono nuovi.\n\nVersione addon: %s' % ADDON.getAddonInfo('version'))
    folder('[B]TV in diretta[/B]', 'tv_menu', icon('tv'), 'Canali gratuiti italiani e di tutto il mondo da più elenchi pubblici.')
    folder('[B]Film gratuiti[/B]', 'ia_menu', icon('film'), 'Migliaia di film completi, gratuiti e di pubblico dominio da Internet Archive.')
    folder('[B]Film per anno[/B]', 'tmdb_years', icon('film'), 'Scegli un anno di uscita, cerca un titolo o un genere.')
    folder('[B]Scopri film[/B]', 'tmdb_menu', icon('discover'), 'Novità, classifiche e piattaforme italiane dove vedere ogni film legalmente (TMDB).')
    folder('[B]Anime e cartoni[/B]', 'anime_menu', icon('anime'), 'Anime e cartoni dai canali ufficiali gratuiti e dai canali TV per ragazzi.')
    folder('Cerca ovunque', 'search_all', icon('search'), 'Cerca un canale TV o un film in tutte le fonti.')
    folder('Preferiti', 'fav_list', icon('fav'))
    folder('Strumenti', 'tools_menu', icon('tools'), 'Verifica canali, svuota la cache, impostazioni.')
    end(cache=False)


# ============================================================ TV
def tv_menu():
    folder('TV Italia - tutti i canali', 'tv_italia', icon('it'), 'Rai, Mediaset, La7, canali tematici e locali.')
    folder('TV Italia per genere', 'tv_italia_groups', icon('it'))
    folder('Canali per categoria (mondo)', 'tv_categories', icon('tv'))
    folder('Canali per paese', 'tv_countries', icon('world'))
    folder('Free-TV: canali gratuiti per paese', 'tv_freetv', icon('world'))
    if any(s('m3u_%d' % i) for i in (1, 2, 3)):
        folder('Le mie liste M3U', 'tv_custom', icon('tv'))
    folder('Cerca canale', 'tv_search', icon('search'))
    folder('Verifica canali italiani funzionanti', 'tv_check', icon('tools'), 'Controlla uno per uno i canali e segna quelli che trasmettono ora.')
    end()


def _filter(chans):
    if sb('hide_geo'):
        chans = [c for c in chans if not c.get('geo')]
    alive = load_json(ALIVE_FILE, {}).get('ok')
    if sb('only_working') and alive:
        ok = set(alive)
        chans = [c for c in chans if c['url'] in ok or any(a in ok for a in c.get('alts', []))]
    return chans


def list_channels(chans, sort=True):
    alive = set(load_json(ALIVE_FILE, {}).get('ok', []))
    chans = _filter(chans)
    if sort:
        chans = sorted(chans, key=lambda c: c['name'].lower())
    items = []
    for c in chans:
        mark = '[COLOR FF5CC28A]●[/COLOR] ' if c['url'] in alive else ''
        geo = ' [COLOR FF8B9A99](solo Italia)[/COLOR]' if c.get('geo') else ''
        li = xbmcgui.ListItem(mark + c['name'] + geo)
        logo = c.get('logo') or icon('tv')
        li.setArt({'thumb': logo, 'icon': logo, 'poster': logo, 'fanart': FANART})
        tag = li.getVideoInfoTag()
        tag.setTitle(c['name'])
        tag.setGenres([c.get('group', '')])
        tag.setPlot('%s\nFonte: %s%s' % (c.get('group', ''), c.get('source', ''), '\nCollegamenti di riserva: %d' % len(c['alts']) if c.get('alts') else ''))
        tag.setMediaType('video')
        li.setProperty('IsPlayable', 'true')
        play = dict(action='play_ch', u=c['url'], n=c['name'], l=c.get('logo', ''), h=json.dumps(c.get('headers') or {}), a=json.dumps(c.get('alts', [])[:4]))
        li.addContextMenuItems([fav_ctx(c['name'], **dict(play, thumb=c.get('logo', '')))])
        items.append((url(**play), li, False))
    xbmcplugin.addDirectoryItems(HANDLE, items, len(items))
    if not items:
        notify('Nessun canale trovato')
    end('videos')


def tv_italia():
    list_channels(S.italia(cfg()))


def tv_italia_groups():
    chans = _filter(S.italia(cfg()))
    groups = {}
    for c in chans:
        groups.setdefault(S.CATEGORIE_IT.get(c['group'].lower(), c['group']), 0)
        groups[S.CATEGORIE_IT.get(c['group'].lower(), c['group'])] += 1
    for g in sorted(groups):
        folder('%s  [COLOR FF8B9A99](%d)[/COLOR]' % (g, groups[g]), 'tv_italia_group', icon('it'), g=g)
    end()


def tv_italia_group(g):
    chans = [c for c in S.italia(cfg()) if S.CATEGORIE_IT.get(c['group'].lower(), c['group']) == g]
    list_channels(chans)


def tv_categories():
    for cid, label in S.categories(cfg()['ttl']):
        folder(label, 'tv_category', icon('tv'), cid=cid)
    end()


def tv_category(cid):
    list_channels(S.category(cid, cfg()))


def tv_countries():
    cs = S.countries(cfg()['ttl'])
    first = [c for c in cs if c['code'] in ('IT', 'SM', 'VA', 'CH')]
    rest = sorted([c for c in cs if c not in first], key=lambda c: c['name'])
    for c in first + rest:
        folder('%s %s' % (c.get('flag', ''), c['name']), 'tv_country', 'https://flagcdn.com/w320/%s.png' % c['code'].lower(), code=c['code'])
    end()


def tv_country(code):
    list_channels(S.country(code, cfg()))


def tv_freetv():
    groups = S.freetv_groups(cfg())
    for g in sorted(groups):
        folder('%s  [COLOR FF8B9A99](%d)[/COLOR]' % (g, len(groups[g])), 'tv_freetv_group', icon('world'), g=g)
    end()


def tv_freetv_group(g):
    list_channels(S.freetv_groups(cfg()).get(g, []), sort=False)


def tv_custom(i=None):
    lists = S.custom([s('m3u_1'), s('m3u_2'), s('m3u_3')], cfg()['ttl'])
    if i is None:
        for n, (label, chans) in enumerate(lists):
            folder('%s  [COLOR FF8B9A99](%d)[/COLOR]' % (label, len(chans)), 'tv_custom', icon('tv'), i=str(n))
        end()
    else:
        list_channels(lists[int(i)][1], sort=False)


def all_channels():
    c = cfg()
    lists = [S.italia(c)]
    if c['iptvorg']:
        lists.append(S._load(S.IPTV + '/index.m3u', 'iptv-org', c['ttl'] * 2))
    if c['freetv']:
        lists.append(S._load(S.FREETV, 'Free-TV', c['ttl']))
    for _, ch in S.custom([s('m3u_1'), s('m3u_2'), s('m3u_3')], c['ttl']):
        lists.append(ch)
    return S.merge(lists)


def tv_search(q=None):
    q = q or xbmcgui.Dialog().input('Nome del canale')
    if not q:
        return end()
    ql = q.lower()
    dp = xbmcgui.DialogProgress(); dp.create(NAME, 'Cerco "%s" in tutti gli elenchi…' % q)
    import re
    rx = re.compile(r'(^|[^a-z0-9])' + re.escape(ql))
    chans = [ch for ch in all_channels() if rx.search(ch['name'].lower())]
    dp.close()
    notify('Trovati %s canali per "%s"' % (scanner.fmt(len(chans)), q))
    info('[B]Trovati %s canali per "%s"[/B]' % (scanner.fmt(len(chans)), q))
    list_channels(chans)


def play_ch(u, n, l='', h='{}', a='[]'):
    headers = json.loads(h or '{}')
    alts = json.loads(a or '[]')
    target = u
    if alts and not net.is_alive(u, headers, timeout=5):
        for alt in alts:
            if net.is_alive(alt, headers, timeout=5):
                target = alt
                break
    li = xbmcgui.ListItem(n, path=m3u.play_url({'url': target, 'headers': headers}))
    li.setArt({'thumb': l, 'icon': l})
    if '.m3u8' in target or '.mpd' in target:
        li.setMimeType('application/vnd.apple.mpegurl' if '.m3u8' in target else 'application/dash+xml')
        li.setContentLookup(False)
        if xbmc.getCondVisibility('System.HasAddon(inputstream.adaptive)'):
            li.setProperty('inputstream', 'inputstream.adaptive')
            if '.mpd' in target:
                li.setProperty('inputstream.adaptive.manifest_type', 'mpd')
            if headers:
                hs = urlencode(headers)
                li.setProperty('inputstream.adaptive.stream_headers', hs)
                li.setProperty('inputstream.adaptive.manifest_headers', hs)
    xbmcplugin.setResolvedUrl(HANDLE, True, li)


def tv_check():
    chans = S.italia(cfg())
    if not xbmcgui.Dialog().yesno(NAME, 'Verifico %d canali italiani.\nCi vorrà circa un minuto. Continuare?' % len(chans)):
        return
    dp = xbmcgui.DialogProgress(); dp.create(NAME, 'Verifica dei canali in corso…')
    ok, done = [], 0
    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = {ex.submit(net.is_alive, c['url'], c.get('headers')): c for c in chans}
        for f in as_completed(futs):
            done += 1
            c = futs[f]
            if f.result():
                ok.append(c['url'])
            if dp.iscanceled():
                break
            dp.update(int(done * 100 / len(chans)), 'Controllati %d di %d\nFunzionanti: %d\n%s' % (done, len(chans), len(ok), c['name']))
    dp.close()
    save_json(ALIVE_FILE, {'ok': ok, 'time': time.time()})
    xbmcgui.Dialog().ok(NAME, 'Canali funzionanti: [B]%d[/B] su %d.\nSono segnati con un pallino verde. Puoi mostrare solo questi dalle impostazioni.' % (len(ok), done))


# ============================================================ Internet Archive
def ia_menu():
    for i, (label, _) in enumerate(S.IA_COLLECTIONS):
        folder(label, 'ia_list', icon('film'), c=str(i))
    folder('Cerca film gratuito', 'ia_search', icon('search'))
    end()


def _ia_items(docs):
    items = []
    for d in docs:
        ident = d['identifier']
        title = d.get('title') or ident
        if isinstance(title, list):
            title = title[0]
        year = d.get('year') or ''
        if isinstance(year, list):
            year = year[0]
        li = xbmcgui.ListItem('%s%s' % (title, ' (%s)' % year if year and str(year)[:4] not in title else ''))
        th = S.ia_thumb(ident)
        li.setArt({'thumb': th, 'poster': th, 'icon': th, 'fanart': th})
        tag = li.getVideoInfoTag()
        tag.setTitle(title)
        tag.setMediaType('movie')
        try:
            tag.setYear(int(str(year)[:4]))
        except ValueError:
            pass
        desc = d.get('description', '')
        if isinstance(desc, list):
            desc = ' '.join(desc)
        import re
        tag.setPlot(re.sub(r'<[^>]+>', '', desc)[:1500])
        if d.get('avg_rating'):
            tag.setRating(float(d['avg_rating']) * 2)
        li.setProperty('IsPlayable', 'true')
        li.addContextMenuItems([fav_ctx(title, 'ia_play', th, ident=ident),
                                ('Scegli il file da riprodurre', 'RunPlugin(%s)' % url(action='ia_choose', ident=ident))])
        items.append((url(action='ia_play', ident=ident), li, False))
    xbmcplugin.addDirectoryItems(HANDLE, items, len(items))


def ia_list(c=None, q=None, page='1', sort='downloads desc'):
    page = int(page)
    rows = int(float(s('page_size') or 40))
    query = q if q is not None else S.IA_COLLECTIONS[int(c)][1]
    if q is not None:
        query = '(title:(%s) OR subject:(%s)) AND mediatype:(movies)' % (q, q) + S.IA_SCOPE + S.LIBERI
    try:
        docs, total = S.ia_search(query, page, rows, sort)
    except Exception:
        notify('Internet Archive non risponde, riprova')
        return end()
    if page == 1 and q is None:
        for key, label in S.IA_SORTS:
            if key != sort:
                folder('[COLOR FF6CC4D8]Ordina: %s[/COLOR]' % label, 'ia_list', icon('tools'), c=c, sort=key)
    if page == 1:
        info('[B]Trovati %s film[/B]' % scanner.fmt(total))
        if q is not None:
            notify('Trovati %s film per "%s"' % (scanner.fmt(total), q))
    _ia_items(docs)
    if page * rows < total:
        kw = {'page': str(page + 1), 'sort': sort}
        if q is not None:
            kw['q'] = q
        else:
            kw['c'] = c
        folder('[B]Pagina successiva (%d)[/B] →' % (page + 1), 'ia_list', icon('next'), **kw)
    end('movies')


def ia_search(q=None):
    q = q or xbmcgui.Dialog().input('Titolo del film (anche in inglese)')
    if not q:
        return end()
    ia_list(q=q)


def ia_play(ident):
    vids, meta = S.ia_files(ident, light=s('ia_quality') == '1')
    if not vids:
        notify('Nessun video riproducibile')
        return xbmcplugin.setResolvedUrl(HANDLE, False, xbmcgui.ListItem())
    li = xbmcgui.ListItem(meta.get('title', ident) if isinstance(meta.get('title'), str) else ident, path=vids[0]['url'])
    li.setArt({'thumb': S.ia_thumb(ident)})
    xbmcplugin.setResolvedUrl(HANDLE, True, li)


def ia_choose(ident):
    vids, meta = S.ia_files(ident)
    if not vids:
        return notify('Nessun video riproducibile')
    labels = ['%s  (%d MB)' % (v['name'], v['size'] // 1048576) for v in vids]
    i = xbmcgui.Dialog().select('Scegli il file', labels)
    if i >= 0:
        xbmc.Player().play(vids[i]['url'], xbmcgui.ListItem(vids[i]['name']))


# ============================================================ TMDB
def tmdb_key():
    k = s('tmdb_key').strip()
    if not k:
        if xbmcgui.Dialog().yesno(NAME, 'Per questa sezione serve una chiave gratuita di TMDB.\n'
                                  'Registrati su themoviedb.org → Impostazioni → API e copia la chiave.\nVuoi inserirla ora?'):
            k = xbmcgui.Dialog().input('Chiave API TMDB')
            if k:
                ADDON.setSetting('tmdb_key', k.strip())
    return k.strip()


def tmdb_menu():
    if not tmdb_key():
        return end()
    catalog.request(PROFILE)
    folder('[B]Ricerca film per anno[/B]', 'tmdb_years', icon('search'))
    folder('[B]Ultime uscite su tutte le piattaforme[/B]', 'catalog_latest', icon('film'))
    folder('Tutte le piattaforme italiane', 'catalog_providers', icon('discover'))
    folder('Scansiona tutte le piattaforme ora', 'catalog_scan', icon('search'))
    folder('Rapporto scansione piattaforme', 'catalog_report', icon('tools'))
    info('Dati: TMDB / JustWatch · disponibilità per paese')
    for i, (label, _, _) in enumerate(S.TMDB_LISTS):
        folder(label, 'tmdb_list', icon('discover'), i=str(i))
    folder('Per genere', 'tmdb_genres', icon('discover'))
    folder('Cerca un film', 'tmdb_search', icon('search'), 'Trova un film e scopri dove vederlo legalmente in Italia.')
    end(cache=False)


def tmdb_years(decade=None):
    from datetime import date
    current = date.today().year
    if decade is not None:
        try:
            start = int(decade)
        except (ValueError, TypeError):
            return end(cache=False)
        years = range(min(start + 9, current), max(start, catalog.FIRST_YEAR) - 1, -1)
        for year in years:
            folder(str(year), 'tmdb_year_menu', icon('film'), year=str(year))
    else:
        folder('Inserisci un anno (1888 - %d)' % current, 'tmdb_year_input', icon('search'))
        for year in range(current, max(current - 10, catalog.FIRST_YEAR - 1), -1):
            folder(str(year), 'tmdb_year_menu', icon('film'), year=str(year))
        for start in range(((current - 10) // 10) * 10, 1879, -10):
            folder('%d - %d' % (max(start, catalog.FIRST_YEAR), min(start + 9, current)),
                   'tmdb_years', icon('film'), decade=str(start))
    end(cache=False)


def tmdb_year_input():
    value = xbmcgui.Dialog().input('Anno di uscita (quattro cifre)')
    if not value:
        return end(cache=False)
    return tmdb_year_menu(value)


def tmdb_year_menu(year):
    try:
        year = str(catalog.valid_year(year))
    except ValueError:
        notify('Anno non valido: scegli dal 1888 a oggi')
        return end(cache=False)
    folder('Tutti i film del ' + year, 'tmdb_list', icon('film'), year=year)
    folder('Disponibili sulle piattaforme del paese selezionato', 'tmdb_list', icon('discover'),
           year=year, available='1')
    folder('Film del ' + year + ' per genere', 'tmdb_genres', icon('discover'), year=year)
    folder('Cerca un titolo del ' + year, 'tmdb_search', icon('search'), year=year)
    end(cache=False)


def tmdb_genres(year=None):
    key = tmdb_key()
    if not key:
        return end(cache=False)
    if year is not None:
        try:
            year = str(catalog.valid_year(year))
        except ValueError:
            return end(cache=False)
    try:
        g = S.tmdb('/genre/movie/list', key, ttl=7 * 86400).get('genres', [])
    except Exception:
        notify('Impossibile caricare i generi TMDB')
        return end(cache=False)
    for x in g:
        kw = {'genre': str(x['id'])}
        if year is not None:
            kw['year'] = year
        folder(x['name'], 'tmdb_list', icon('discover'), **kw)
    end()


def tmdb_list(i=None, genre=None, q=None, page='1', provider=None, latest=None, year=None, available=None):
    key = tmdb_key()
    if not key:
        return end()
    region = catalog.region_code(s('region'))
    if year is not None:
        try:
            year = str(catalog.valid_year(year))
        except ValueError:
            notify('Anno non valido')
            return end(cache=False)
    if q:
        try:
            movies, total, partial = catalog.search(key, q, region, year=year)
        except Exception:
            notify('Ricerca TMDB non riuscita: controlla rete e chiave API')
            return end(cache=False)
        info('%d risultati datati distinti%s' % (len(movies), ' (prime 5 pagine di %d risultati)' % total if partial else ''))
        movie_items(movies)
        return end('movies', cache=False)
    elif year is not None:
        path, params = '/discover/movie', catalog.year_params(year, genre, available == '1', region)
    elif provider or latest or genre:
        path, params = '/discover/movie', catalog.recent_params(region, days=365 if genre else catalog.DAYS)
        if provider:
            params.update({'watch_region': region, 'with_watch_providers': provider,
                           'with_watch_monetization_types': catalog.KINDS})
        if genre:
            params['with_genres'] = genre
    else:
        _, path, params = S.TMDB_LISTS[int(i)]
        params = dict(params)
        if 'watch_region' in params:
            params['watch_region'] = s('region') or 'IT'
    params['page'] = page
    params['include_adult'] = 'false'
    try:
        d = S.tmdb(path, key, params, ttl=0, strict=True)
    except Exception:
        notify('TMDB non risponde: controlla la chiave API')
        return end()
    if page == '1':
        tot = scanner.fmt(d.get('total_results', 0))
        info('[B]Trovati %s film[/B]' % tot)
        if q:
            notify('Trovati %s film per "%s"' % (tot, q))
    movies = d.get('results', [])
    if year is not None:
        movies = catalog.year_movies(movies, year)
    elif provider or latest or genre:
        movies = catalog.unique_movies(movies)
    movie_items(movies)
    p = int(page)
    if p < min(d.get('total_pages', 1), 500):
        kw = {'page': str(p + 1)}
        if year is not None:
            kw['year'] = year
            if genre: kw['genre'] = genre
            if available: kw['available'] = available
        elif provider: kw['provider'] = provider
        elif latest: kw['latest'] = latest
        elif genre: kw['genre'] = genre
        else: kw['i'] = i
        folder('[B]Pagina successiva (%d)[/B] →' % (p + 1), 'tmdb_list', icon('next'), **kw)
    end('movies', cache=False)


def movie_items(movies):
    for m in movies:
        title = m.get('title') or m.get('original_title') or 'Film'
        dt = m.get('release_date') or ''
        poster = S.TMDB_IMG + 'w500' + m['poster_path'] if m.get('poster_path') else icon('film')
        back = S.TMDB_IMG + 'w1280' + m['backdrop_path'] if m.get('backdrop_path') else FANART
        label = '%s (%s)' % (title, dt) if dt else title
        li = xbmcgui.ListItem(label)
        li.setArt({'thumb': poster, 'poster': poster, 'fanart': back, 'icon': poster})
        genres = [GENRES_IT[g] for g in m.get('genre_ids', []) if g in GENRES_IT]
        data = {'title': title, 'originaltitle': m.get('original_title', ''), 'plot': m.get('overview', ''),
                'mediatype': 'movie', 'rating': float(m.get('vote_average') or 0), 'genre': genres}
        if len(dt) >= 4 and dt[:4].isdigit():
            data['year'] = int(dt[:4])
        li.setInfo('video', data)
        if m.get('id'):
            xbmcplugin.addDirectoryItem(HANDLE, url(action='tmdb_movie', id=str(m['id'])), li, True)


GENRES_IT = {28: 'Azione', 12: 'Avventura', 16: 'Animazione', 35: 'Commedia', 80: 'Crime',
             99: 'Documentario', 18: 'Drammatico', 10751: 'Famiglia', 14: 'Fantasy',
             36: 'Storia', 27: 'Horror', 10402: 'Musica', 9648: 'Mistero',
             10749: 'Romantico', 878: 'Fantascienza', 10770: 'Film TV', 53: 'Thriller',
             10752: 'Guerra', 37: 'Western'}


def catalog_latest(page='1'):
    region = catalog.region_code(s('region'))
    rep = catalog.read(PROFILE, region)
    if not rep:
        info('Scansione non ancora disponibile: mostro le uscite TMDB')
        return tmdb_list(latest='1', page=page)
    rows = catalog.unique_movies(rep.get('movies', []))
    info('%d film distinti · scansione %s · %d piattaforme con errori' %
         (len(rows), time.strftime('%d/%m %H:%M', time.localtime(rep['time'])), rep.get('failed', 0)))
    n = 40
    p = max(1, int(page))
    movie_items(rows[(p - 1)*n:p*n])
    if p*n < len(rows):
        folder('Pagina successiva →', 'catalog_latest', icon('next'), page=str(p+1))
    end('movies', cache=False)


def catalog_providers():
    key = tmdb_key()
    region = catalog.region_code(s('region'))
    if not key:
        return end(cache=False)
    try:
        prov = catalog.providers(key, region)
        info('%d piattaforme indicizzate in %s · JustWatch' % (len(prov), region))
    except Exception:
        prov = catalog.read(PROFILE, region).get('providers', [])
        info('Aggiornamento non riuscito: elenco locale precedente')
    for p in prov:
        logo = S.TMDB_IMG + 'w154' + p['logo_path'] if p.get('logo_path') else icon('discover')
        folder(p['provider_name'], 'tmdb_list', logo, provider=str(p['provider_id']))
    end(cache=False)


def catalog_scan():
    key = tmdb_key()
    if not key:
        return end(cache=False)
    d = xbmcgui.DialogProgress()
    d.create(NAME, 'Scansione piattaforme TMDB / JustWatch')
    try:
        rep = catalog.scan(PROFILE, key, s('region'), lambda p, t: (d.update(p, t), d.iscanceled())[1])
        if rep:
            notify('%d film distinti, %d piattaforme con errori' % (len(rep['movies']), rep['failed']))
        else:
            notify('Scansione annullata o già in esecuzione')
    except Exception:
        notify('Scansione non riuscita: verifica rete e chiave TMDB')
    finally:
        d.close()
    return catalog_report()


def catalog_report():
    rep = catalog.read(PROFILE, s('region'))
    if not rep:
        info('Nessuna scansione completata')
    else:
        info('%d film distinti · %s · ultimi %d giorni' % (len(rep['movies']), time.strftime('%d/%m/%Y %H:%M', time.localtime(rep['time'])), rep['days']))
        info('TMDB / JustWatch · massimo 2 pagine per piattaforma')
        for r in rep['reports']:
            label = '%s: %s (%d di %d record)' % (r['name'], 'OK' if r['ok'] else 'ERRORE/PARZIALE', r['loaded'], r['total'])
            folder(label, 'tmdb_list', icon('discover'), provider=str(r['id']))
    end(cache=False)


def tmdb_search(q=None, year=None):
    q = q or xbmcgui.Dialog().input('Titolo del film' + (' (' + str(year) + ')' if year else ''))
    if not q:
        return end()
    tmdb_list(q=q, year=year)


def tmdb_movie(id):
    key = tmdb_key()
    if not key:
        return end(cache=False)
    try:
        m = S.tmdb('/movie/%s' % id, key, {'append_to_response': 'videos,watch/providers,credits', 'include_video_language': 'it,en'}, ttl=0, strict=True)
    except Exception:
        notify('Scheda film o disponibilità non verificabile al momento')
        return end(cache=False)
    title = m.get('title', '')
    year = (m.get('release_date') or '')[:4]
    poster = S.TMDB_IMG + 'w500' + m['poster_path'] if m.get('poster_path') else icon('film')
    back = S.TMDB_IMG + 'w1280' + m['backdrop_path'] if m.get('backdrop_path') else FANART
    director = ', '.join(c['name'] for c in m.get('credits', {}).get('crew', []) if c.get('job') == 'Director')
    cast = ', '.join(c['name'] for c in m.get('credits', {}).get('cast', [])[:6])
    info = '%s\n\n[B]Regia:[/B] %s\n[B]Cast:[/B] %s\n[B]Durata:[/B] %s min · [B]Voto:[/B] %.1f' % (
        m.get('overview', ''), director, cast, m.get('runtime') or '?', m.get('vote_average') or 0)

    def add(label, action, th=None, playable=False, **kw):
        li = xbmcgui.ListItem(label)
        li.setArt({'thumb': th or poster, 'poster': poster, 'fanart': back, 'icon': th or poster})
        li.setInfo('video', {'title': title, 'plot': info, 'mediatype': 'movie'})
        if playable:
            li.setProperty('IsPlayable', 'true')
        xbmcplugin.addDirectoryItem(HANDLE, url(action=action, **kw), li, not playable)

    # Trailer
    vids = [v for v in m.get('videos', {}).get('results', []) if v.get('site') == 'YouTube' and v.get('type') in ('Trailer', 'Teaser')]
    vids.sort(key=lambda v: (v.get('iso_639_1') != 'it', v.get('type') != 'Trailer'))
    for v in vids[:3]:
        add('[COLOR FFF0A04B]▶ Trailer[/COLOR] %s %s' % (v.get('name', ''), '(ITA)' if v.get('iso_639_1') == 'it' else ''), 'yt_play', playable=True, vid=v['key'])

    # Dove vederlo
    region = (s('region') or 'IT').upper()
    pr = m.get('watch/providers', {}).get('results', {}).get(region, {})
    kinds = [('free', 'Gratis'), ('ads', 'Gratis con pubblicità'), ('flatrate', 'In abbonamento'), ('rent', 'Noleggio'), ('buy', 'Acquisto')]
    found = False
    add('Fonti disponibilità: TMDB / JustWatch', 'noop')
    add('HD/4K: qualità da verificare sul servizio ufficiale', 'noop')
    for k, label in kinds:
        for p in pr.get(k, []):
            found = True
            logo = S.TMDB_IMG + 'w154' + p['logo_path'] if p.get('logo_path') else None
            add('[COLOR FF6CC4D8]%s:[/COLOR] %s' % (label, p['provider_name']), 'provider_info', logo, link=pr.get('link', ''))
    if not found:
        add('[COLOR FF8B9A99]Nessuna piattaforma italiana disponibile al momento[/COLOR]', 'noop')

    # Versione gratuita su Internet Archive
    add('[COLOR FF5CC28A]Cerca versione gratuita su Internet Archive[/COLOR]', 'ia_list', icon('film'), q=m.get('original_title') or title)
    # Film simili
    add('Film simili', 'tmdb_similar', icon('discover'), id=id)
    end('videos', cache=False)


def provider_info(link=''):
    xbmcgui.Dialog().ok(NAME, 'Disponibilità indicata da JustWatch tramite TMDB. Apri il servizio ufficiale o visita la pagina delle offerte dal browser:\n' + link)
    end(cache=False)


def tmdb_similar(id, page='1'):
    key = tmdb_key()
    d = S.tmdb('/movie/%s/recommendations' % id, key, {'page': page})
    for m in d.get('results', []):
        title = m.get('title'); year = (m.get('release_date') or '')[:4]
        poster = S.TMDB_IMG + 'w500' + m['poster_path'] if m.get('poster_path') else icon('film')
        folder('%s%s' % (title, ' (%s)' % year if year else ''), 'tmdb_movie', poster, m.get('overview', ''), id=str(m['id']))
    end('movies')


# ============================================================ Anime e cartoni
def has_youtube():
    return xbmc.getCondVisibility('System.HasAddon(plugin.video.youtube)')


def need_youtube():
    if has_youtube():
        return True
    if xbmcgui.Dialog().yesno(NAME, 'Per questi canali serve l\'addon YouTube ufficiale di Kodi.\nVuoi installarlo ora?'):
        xbmc.executebuiltin('InstallAddon(plugin.video.youtube)', True)
    return has_youtube()


def anime_menu():
    for label, cid, plot in ANIME_YT:
        li = xbmcgui.ListItem(label)
        li.setArt({'thumb': icon('anime'), 'icon': icon('anime'), 'fanart': FANART})
        li.getVideoInfoTag().setPlot(plot + '\n(canale YouTube ufficiale)')
        xbmcplugin.addDirectoryItem(HANDLE, url(action='yt_channel', cid=cid), li, True)
    folder('Canali TV per ragazzi e animazione (Italia)', 'tv_italia_kids', icon('tv'))
    folder('Canali TV di animazione (mondo)', 'tv_category', icon('tv'), cid='animation')
    folder('Cartoni animati classici (Internet Archive)', 'ia_list', icon('film'), c='8')
    folder('Film d\'animazione (Internet Archive)', 'ia_list', icon('film'), c='12')
    end()


def tv_italia_kids():
    chans = [c for c in S.italia(cfg()) if c['group'].lower() in ('kids', 'animation', 'family') or any(
        w in c['name'].lower() for w in ('kids', 'gulp', 'yoyo', 'boing', 'cartoon', 'frisbee', 'k2', 'super!', 'cartoonito', 'deakids'))]
    list_channels(chans)


def yt_channel(cid):
    if need_youtube():
        xbmc.executebuiltin('Container.Update(plugin://plugin.video.youtube/channel/%s/)' % cid)
    end()


def yt_play(vid):
    if not need_youtube():
        return xbmcplugin.setResolvedUrl(HANDLE, False, xbmcgui.ListItem())
    li = xbmcgui.ListItem(path='plugin://plugin.video.youtube/play/?video_id=%s' % vid)
    xbmcplugin.setResolvedUrl(HANDLE, True, li)


# ============================================================ novità e scansione
def news_menu():
    rep = scanner.last_report(PROFILE)
    nov = scanner.novita(PROFILE)
    folder('[COLOR FF6CC4D8][B]Avvia una nuova scansione ora[/B][/COLOR]', 'scan_now', icon('search'), 'Controlla tutte le fonti TV e film e conta le novità.')
    if rep:
        when = time.strftime('%d/%m/%Y alle %H:%M', time.localtime(rep['time']))
        folder('Ultima scansione: %s  [COLOR FF8B9A99](%ss)[/COLOR]' % (when, rep.get('duration', '?')), 'scan_report', icon('tools'), scanner.summary(rep))
        folder('Nuovi canali TV  [COLOR FF5CC28A](%s)[/COLOR]' % scanner.fmt(len(nov.get('channels', []))), 'news_channels', icon('tv'),
               'Canali comparsi negli elenchi rispetto alla scansione precedente.' if not rep.get('first') else 'Dalla prossima scansione qui compariranno i canali nuovi.')
        folder('Nuovi film  [COLOR FF5CC28A](%s)[/COLOR]' % scanner.fmt(len(nov.get('films', []))), 'news_films', icon('film'),
               'Film aggiunti alle raccolte gratuite di Internet Archive dall\'ultima scansione.')
        folder('Rapporto dettagliato per fonte', 'scan_report', icon('tools'))
    folder('Scansiona tutte le piattaforme film', 'catalog_scan', icon('discover'))
    folder('Rapporto piattaforme film', 'catalog_report', icon('tools'))
    folder('Versione installata: %s' % ADDON.getAddonInfo('version'), 'check_update', icon('tools'), 'Seleziona per controllare subito se c\'è un aggiornamento.')
    end(cache=False)


def scan_now():
    dp = xbmcgui.DialogProgress()
    dp.create(NAME, 'Avvio scansione…')

    def prog(p, t):
        dp.update(p, t)
        return dp.iscanceled()
    try:
        r = scanner.scan(PROFILE, cfg(), [s('m3u_%d' % i) for i in (1, 2, 3)], prog)
    finally:
        dp.close()
    if not r:
        return notify('Scansione annullata')
    xbmcgui.Dialog().ok(NAME, '[B]Scansione completata[/B]\n%s\n\nDurata: %ss' % (scanner.summary(r), r['duration']))
    xbmc.executebuiltin('Container.Refresh')


def scan_report():
    r = scanner.last_report(PROFILE)
    if not r:
        return notify('Nessuna scansione eseguita')
    f = scanner.fmt
    lines = ['[B]%s[/B]' % scanner.summary(r), '', '[B]FONTI TV[/B]']
    for x in r['tv_sources']:
        lines.append('%s %s: %s canali%s' % ('●' if x['ok'] else '✕', x['name'], f(x['count']), '' if r.get('first') else ' · %s nuovi' % f(x['new'])))
    lines += ['', 'Canali distinti in totale: %s' % f(r['tv_distinct']), '', '[B]FILM GRATUITI (Internet Archive)[/B]']
    for x in r['ia_sources']:
        lines.append('%s %s: %s film · %s nuovi' % ('●' if x['ok'] else '✕', x['name'], f(x['count']), f(x['new'])))
    lines += ['', 'Novità dal %s' % r['ia_since'].replace('T', ' ').replace('Z', ' UTC')]
    xbmcgui.Dialog().textviewer('%s - rapporto scansione' % NAME, '\n'.join(lines))


def news_channels():
    list_channels(scanner.novita(PROFILE).get('channels', []))


def news_films():
    films = scanner.novita(PROFILE).get('films', [])
    _ia_items(films)
    end('movies', cache=False)


def check_update():
    lv, rv = updater.check()
    if rv is None:
        return notify('Impossibile contattare GitHub')
    if updater.vtuple(rv) > updater.vtuple(lv):
        updater.update_if_needed()
        xbmcgui.Dialog().ok(NAME, 'Aggiornato dalla versione %s alla %s.' % (lv, rv))
        xbmc.executebuiltin('Container.Refresh')
    else:
        notify('Hai già l\'ultima versione (%s)' % lv)


# ============================================================ ricerca globale
def search_all():
    q = xbmcgui.Dialog().input('Cosa cerchi? (canale o film)')
    if not q:
        return end()
    folder('Canali TV con "%s"' % q, 'tv_search', icon('tv'), q=q)
    folder('Film gratuiti con "%s" (Internet Archive)' % q, 'ia_list', icon('film'), q=q)
    folder('Dove vedere "%s" (TMDB)' % q, 'tmdb_search', icon('discover'), q=q)
    end(cache=False)


# ============================================================ preferiti
def fav_add(item):
    it = json.loads(item)
    favs = load_json(FAV_FILE, [])
    if not any(f['url'] == it['url'] for f in favs):
        favs.append(it)
        save_json(FAV_FILE, favs)
    notify('Aggiunto ai preferiti')


def fav_del(u):
    favs = [f for f in load_json(FAV_FILE, []) if f['url'] != u]
    save_json(FAV_FILE, favs)
    xbmc.executebuiltin('Container.Refresh')


def fav_list():
    favs = load_json(FAV_FILE, [])
    for f in favs:
        li = xbmcgui.ListItem(f['label'])
        th = f.get('thumb') or ICON
        li.setArt({'thumb': th, 'icon': th, 'fanart': FANART})
        if not f.get('folder'):
            li.setProperty('IsPlayable', 'true')
        li.addContextMenuItems([('Rimuovi dai preferiti', 'RunPlugin(%s)' % url(action='fav_del', u=f['url']))])
        xbmcplugin.addDirectoryItem(HANDLE, f['url'], li, bool(f.get('folder')))
    if not favs:
        notify('Nessun preferito: tieni premuto OK su un canale o un film per aggiungerlo')
    end(cache=False)


# ============================================================ strumenti
def tools_menu():
    folder('Scansiona tutte le fonti ora', 'scan_now', icon('search'))
    folder('Controlla aggiornamenti dell\'addon', 'check_update', icon('tools'))
    folder('Verifica canali italiani funzionanti', 'tv_check', icon('tools'))
    folder('Aggiorna tutti gli elenchi (svuota cache)', 'clear', icon('tools'))
    folder('Impostazioni', 'settings', icon('tools'))
    folder('Informazioni sulle fonti', 'about', icon('tools'))
    end(cache=False)


def about():
    xbmcgui.Dialog().textviewer(NAME,
        '[B]Fonti TV[/B]\n'
        '• iptv-org (github.com/iptv-org/iptv): elenco pubblico di canali trasmessi gratuitamente in streaming\n'
        '• Free-TV/IPTV (github.com/Free-TV/IPTV): solo canali gratuiti e ufficiali\n'
        '• Le tue liste M3U personali (impostazioni)\n\n'
        '[B]Film[/B]\n'
        '• Internet Archive (archive.org): film di pubblico dominio e con licenza libera\n'
        '• TMDB (themoviedb.org): catalogo, trailer e piattaforme dove vedere i film legalmente\n\n'
        '[B]Anime e cartoni[/B]\n'
        '• Canali YouTube ufficiali (Yamato, DYNIT, Rai Kids, Gundam, Muse Asia, Toei)\n\n'
        'Questo addon non ospita contenuti e non usa siti di streaming non autorizzati.')


def router():
    a = ARGS.pop('action', None)
    routes = {
        None: root, 'tv_menu': tv_menu, 'tv_italia': tv_italia, 'tv_italia_groups': tv_italia_groups, 'tv_italia_group': tv_italia_group,
        'tv_categories': tv_categories, 'tv_category': tv_category, 'tv_countries': tv_countries, 'tv_country': tv_country,
        'tv_freetv': tv_freetv, 'tv_freetv_group': tv_freetv_group, 'tv_custom': tv_custom, 'tv_search': tv_search,
        'tv_check': tv_check, 'play_ch': play_ch, 'tv_italia_kids': tv_italia_kids,
        'ia_menu': ia_menu, 'ia_list': ia_list, 'ia_search': ia_search, 'ia_play': ia_play, 'ia_choose': ia_choose,
        'tmdb_menu': tmdb_menu, 'tmdb_list': tmdb_list, 'tmdb_genres': tmdb_genres, 'tmdb_search': tmdb_search,
        'tmdb_years': tmdb_years, 'tmdb_year_input': tmdb_year_input, 'tmdb_year_menu': tmdb_year_menu,
        'tmdb_movie': tmdb_movie, 'tmdb_similar': tmdb_similar, 'provider_info': provider_info,
        'catalog_latest': catalog_latest, 'catalog_providers': catalog_providers,
        'catalog_scan': catalog_scan, 'catalog_report': catalog_report,
        'anime_menu': anime_menu, 'yt_channel': yt_channel, 'yt_play': yt_play,
        'search_all': search_all, 'fav_add': fav_add, 'fav_del': fav_del, 'fav_list': fav_list,
        'tools_menu': tools_menu, 'about': about,
        'news_menu': news_menu, 'scan_now': scan_now, 'scan_report': scan_report, 'news_channels': news_channels,
        'news_films': news_films, 'noop': noop, 'check_update': check_update,
        'clear': lambda: notify('Cache svuotata: %d elenchi saranno riscaricati' % net.clear_cache()),
        'settings': lambda: ADDON.openSettings(),
        'noop': lambda **k: None,
    }
    fn = routes.get(a)
    if fn is None:
        return root()
    fn(**ARGS)


if __name__ == '__main__':
    router()
