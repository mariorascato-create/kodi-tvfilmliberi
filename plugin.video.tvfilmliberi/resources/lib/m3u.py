# -*- coding: utf-8 -*-
"""Lettura di playlist M3U/M3U8 (formato esteso IPTV)."""
import re

_ATTR = re.compile(r'([\w-]+)="([^"]*)"')


def parse(text, source=''):
    channels = []
    cur = None
    opts = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith('#EXTINF'):
            attrs = dict(_ATTR.findall(line))
            # il nome è dopo la virgola che segue gli attributi (che possono contenere virgole)
            rest = re.sub(r'[\w-]+="[^"]*"', '', line)
            name = rest.partition(',')[2]
            cur = {
                'name': name.strip() or attrs.get('tvg-name', 'Canale'),
                'logo': attrs.get('tvg-logo', ''),
                'group': (attrs.get('group-title', '') or 'Altro').split(';')[0].strip() or 'Altro',
                'id': attrs.get('tvg-id', ''),
                'country': attrs.get('tvg-country', ''),
                'source': source,
            }
            opts = {}
        elif line.startswith('#EXTVLCOPT:'):
            k, _, v = line[11:].partition('=')
            k = k.strip().lower()
            if k == 'http-user-agent':
                opts['User-Agent'] = v.strip()
            elif k == 'http-referrer':
                opts['Referer'] = v.strip()
        elif line.startswith('#EXTGRP:') and cur is not None:
            cur['group'] = line[8:].strip() or cur['group']
        elif line.startswith('#'):
            continue
        elif cur is not None:
            cur['url'] = line
            cur['headers'] = dict(opts)
            cur['geo'] = 'Ⓖ' in cur['name'] or '[Geo-blocked]' in cur['name']
            cur['name'] = clean_name(cur['name'])
            channels.append(cur)
            cur = None
            opts = {}
    return channels


def clean_name(n):
    n = n.replace('Ⓖ', '').replace('Ⓨ', '').replace('Ⓢ', '').replace('[Geo-blocked]', '').replace('[Not 24/7]', '')
    return re.sub(r'\s+', ' ', n).strip()


def key(name):
    """Chiave per riconoscere lo stesso canale in elenchi diversi."""
    n = name.lower()
    n = re.sub(r'\((\d{3,4}p|hd|sd|fhd|4k)\)', '', n)
    n = re.sub(r'\b(hd|sd|fhd|uhd|4k|italia|italy|it)\b', '', n)
    return re.sub(r'[^a-z0-9]', '', n)


def play_url(ch):
    """URL con intestazioni nel formato Kodi (url|Header=valore)."""
    h = ch.get('headers') or {}
    if not h:
        return ch['url']
    from urllib.parse import quote
    return ch['url'] + '|' + '&'.join('%s=%s' % (k, quote(v)) for k, v in h.items())
