# -*- coding: utf-8 -*-
"""Aggiornamento automatico: confronta la versione installata con quella su GitHub
e, se ce n'è una più recente, la installa subito (senza aspettare Kodi)."""
import os, re, time, zipfile, io
from urllib.request import Request, urlopen

import xbmc, xbmcaddon, xbmcvfs

ADDON_ID = 'plugin.video.tvfilmliberi'
REPO_ID = 'repository.tvfilmliberi'
BASE = 'https://mariorascato-create.github.io/kodi-tvfilmliberi/repo/'
UA = 'Kodi-TVFilmLiberi-Updater'


def _get(url, timeout=10):
    sep = '&' if '?' in url else '?'
    r = urlopen(Request(url + sep + 't=%d' % int(time.time()), headers={'User-Agent': UA, 'Cache-Control': 'no-cache'}), timeout=timeout)
    return r.read()


def vtuple(v):
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r'[.\-]', v))


def local_version(addon_id=ADDON_ID):
    try:
        return xbmcaddon.Addon(addon_id).getAddonInfo('version')
    except Exception:
        return '0'


def remote_versions():
    xml = _get(BASE + 'addons.xml').decode('utf-8')
    out = {}
    for m in re.finditer(r'<addon\s[^>]*?id="([^"]+)"[^>]*?version="([^"]+)"', xml):
        out[m.group(1)] = m.group(2)
    # l'ordine degli attributi può variare
    for m in re.finditer(r'<addon\s[^>]*?version="([^"]+)"[^>]*?id="([^"]+)"', xml):
        out.setdefault(m.group(2), m.group(1))
    return out


def check():
    """Restituisce (versione_installata, versione_online) per l'addon."""
    try:
        rv = remote_versions().get(ADDON_ID, '0')
    except Exception:
        return local_version(), None
    return local_version(), rv


def install(addon_id, version):
    """Scarica lo zip della nuova versione e lo estrae nella cartella degli addon."""
    data = _get('%s%s/%s-%s.zip' % (BASE, addon_id, addon_id, version), timeout=60)
    dest = xbmcvfs.translatePath('special://home/addons/')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if not n.startswith(addon_id + '/') or '..' in n:
                continue
            z.extract(n, dest)
    # Kodi rilegge addon.xml e registra la nuova versione
    xbmc.executebuiltin('UpdateLocalAddons')
    return True


def update_if_needed(notify=None):
    """Aggiorna addon e repository se online c'è una versione più nuova.
    Restituisce la nuova versione installata oppure None."""
    try:
        remote = remote_versions()
    except Exception:
        return None
    done = None
    for aid in (ADDON_ID, REPO_ID):
        rv = remote.get(aid)
        if not rv:
            continue
        lv = local_version(aid)
        if lv == '0' and aid == REPO_ID:
            continue
        if vtuple(rv) > vtuple(lv):
            try:
                install(aid, rv)
                if aid == ADDON_ID:
                    done = rv
            except Exception as e:
                xbmc.log('[TVFilmLiberi] aggiornamento %s fallito: %s' % (aid, e), xbmc.LOGWARNING)
    if done:
        xbmc.executebuiltin('UpdateAddonRepos')
        if notify:
            notify('Aggiornato alla versione %s' % done)
    return done
