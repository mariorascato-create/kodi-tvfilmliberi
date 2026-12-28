# -*- coding: utf-8 -*-
"""Download con cache su disco."""
import os, json, time, hashlib, gzip
from urllib.request import Request, urlopen
from urllib.parse import urlencode

UA = 'Mozilla/5.0 (Linux; Android 11; AFTKA) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36 Kodi'

_cache_dir = None


def set_cache_dir(path):
    global _cache_dir
    _cache_dir = path
    if not os.path.isdir(path):
        os.makedirs(path)


def _cache_file(url):
    return os.path.join(_cache_dir, hashlib.md5(url.encode('utf-8')).hexdigest() + '.cache')


def fetch(url, ttl=3600, params=None, headers=None, timeout=20, stale=True):
    """Restituisce il testo della risposta. ttl in secondi (0 = nessuna cache)."""
    if params:
        url = url + ('&' if '?' in url else '?') + urlencode(params)
    cf = _cache_file(url) if _cache_dir else None
    if cf and ttl and os.path.exists(cf) and time.time() - os.path.getmtime(cf) < ttl:
        with open(cf, 'r', encoding='utf-8') as f:
            return f.read()
    h = {'User-Agent': UA, 'Accept-Encoding': 'gzip'}
    if headers:
        h.update(headers)
    try:
        r = urlopen(Request(url, headers=h), timeout=timeout)
        data = r.read()
        if r.headers.get('Content-Encoding') == 'gzip':
            data = gzip.decompress(data)
        text = data.decode('utf-8', 'replace')
    except Exception:
        # In caso di errore usa la copia in cache anche se scaduta
        if stale and cf and os.path.exists(cf):
            with open(cf, 'r', encoding='utf-8') as f:
                return f.read()
        raise
    if cf and ttl:
        with open(cf, 'w', encoding='utf-8') as f:
            f.write(text)
    return text


def fetch_json(url, ttl=3600, params=None, headers=None, stale=True):
    return json.loads(fetch(url, ttl, params, headers, stale=stale))


def is_alive(url, headers=None, timeout=6):
    """Controlla se un flusso risponde (usato per la verifica dei canali)."""
    h = {'User-Agent': UA}
    if headers:
        h.update(headers)
    try:
        r = urlopen(Request(url, headers=h), timeout=timeout)
        code = r.getcode()
        chunk = r.read(2048)
        r.close()
        return 200 <= code < 400 and len(chunk) > 0
    except Exception:
        return False


def clear_cache():
    n = 0
    if _cache_dir and os.path.isdir(_cache_dir):
        for f in os.listdir(_cache_dir):
            if f.endswith('.cache'):
                try:
                    os.remove(os.path.join(_cache_dir, f)); n += 1
                except OSError:
                    pass
    return n
