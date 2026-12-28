# -*- coding: utf-8 -*-
"""Servizio in background: aggiorna l'addon appena esce una nuova versione
e scansiona periodicamente le fonti alla ricerca di nuovi canali e film."""
import os, time
import xbmc, xbmcaddon, xbmcgui, xbmcvfs

from resources.lib import updater, scanner, net, catalog

CHECK_UPDATE_EVERY = 30 * 60      # controllo aggiornamenti ogni 30 minuti


def addon():
    return xbmcaddon.Addon('plugin.video.tvfilmliberi')


def notify(msg, t=6000):
    a = addon()
    xbmcgui.Dialog().notification(a.getAddonInfo('name'), msg, os.path.join(a.getAddonInfo('path'), 'icon.png'), t)


def cfg(a):
    try:
        ttl = int(float(a.getSetting('cache_hours') or 6)) * 3600
    except ValueError:
        ttl = 6 * 3600
    return {'iptvorg': a.getSetting('src_iptvorg') == 'true', 'freetv': a.getSetting('src_freetv') == 'true', 'ttl': ttl}


def run_scan(a, profile):
    r = scanner.scan(profile, cfg(a), [a.getSetting('m3u_%d' % i) for i in (1, 2, 3)])
    if r and a.getSetting('scan_notify') != 'false':
        notify(scanner.summary(r), 9000)
    if r:
        xbmc.executebuiltin('SetProperty(tvfl.scan,%d,10000)' % int(time.time()))


def main():
    mon = xbmc.Monitor()
    a = addon()
    profile = xbmcvfs.translatePath(a.getAddonInfo('profile'))
    net.set_cache_dir(os.path.join(profile, 'cache'))
    if mon.waitForAbort(15):
        return
    last_upd = 0
    last_catalog = 0
    last_request = 0
    last_tv_check = 0
    while not mon.abortRequested():
        a = addon()
        now = time.time()
        # 1) aggiornamento automatico
        if a.getSetting('auto_update') != 'false' and now - last_upd > CHECK_UPDATE_EVERY:
            last_upd = now
            new = updater.update_if_needed()
            if new:
                notify('TV e Film Liberi aggiornato alla versione %s' % new)
        # 2) richieste di aggiornamento a ogni apertura e scansione periodica
        key = a.getSetting('tmdb_key').strip()
        region = catalog.region_code(a.getSetting('region'))
        try:
            requested = os.path.getmtime(os.path.join(profile, 'catalog_refresh'))
        except OSError:
            requested = 0
        try:
            hours = max(1, float(a.getSetting('scan_hours') or 6))
        except ValueError:
            hours = 6
        auto = a.getSetting('scan_auto') != 'false'
        existing = catalog.read(profile, region)
        due = auto and now - max(existing.get('time', 0), last_catalog) >= hours * 3600
        if key and (requested > last_request or due):
            last_request = requested
            last_catalog = now
            try:
                result = catalog.scan(profile, key, region)
                if result and auto and a.getSetting('scan_notify') != 'false':
                    notify('Catalogo: %d film distinti, %d piattaforme con errori' %
                           (len(result['movies']), result['failed']))
            except Exception:
                xbmc.log('[TVFilmLiberi] scansione catalogo non riuscita', xbmc.LOGWARNING)
        # 3) scansione automatica delle fonti TV/Internet Archive
        if auto and now - last_tv_check >= 300:
            last_tv_check = now
            try:
                hours = float(a.getSetting('scan_hours') or 6)
            except ValueError:
                hours = 6
            rep = scanner.last_report(profile)
            if not rep or now - rep.get('time', 0) > hours * 3600:
                try:
                    run_scan(a, profile)
                except Exception as e:
                    xbmc.log('[TVFilmLiberi] scansione fallita: %s' % e, xbmc.LOGWARNING)
        if mon.waitForAbort(5):
            break


if __name__ == '__main__':
    main()
