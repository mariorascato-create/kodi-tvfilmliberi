# TV e Film Liberi · addon Kodi

Addon per **Kodi 19, 20, 21 e successivi** (Fire TV Stick, Android TV, PC) con:

- **TV in diretta**: oltre 600 canali italiani gratuiti (Rai, Mediaset, La7, tematici, locali) e migliaia di canali da tutto il mondo, divisi per genere, categoria e paese. Più elenchi pubblici uniti senza doppioni, collegamenti di riserva automatici, ricerca, preferiti e **verifica dei canali funzionanti**.
- **Film gratuiti**: migliaia di film completi di pubblico dominio da Internet Archive (classici, noir, western, horror, film muti, cartoni, documentari, film in italiano) con ricerca e ordinamento.
- **Scopri film**: novità, classifiche, film al cinema, generi, **trailer** e **piattaforme italiane dove vedere ogni film** (Netflix, Prime Video, Disney+, RaiPlay, noleggio…), tramite TMDB.
- **Anime e cartoni**: canali YouTube ufficiali gratuiti (Yamato Animation, DYNIT, Rai Kids, Gundam Channel, Muse Asia, Toei Animation) e canali TV per ragazzi.

## Installazione su Fire TV Stick

1. Installa **Kodi** sulla Fire Stick: dalla Home cerca l'app **Downloader**, installala e apri l'indirizzo `https://kodi.tv/download/android` (scegli la versione **ARMV7A 32 bit**). Prima abilita *Impostazioni → La mia Fire TV → Opzioni sviluppatore → Installa app sconosciute → Downloader*.
2. Apri Kodi → ⚙️ **Impostazioni → Sistema → Addon** → attiva **Sorgenti sconosciute**.
3. ⚙️ **Impostazioni → File manager → Aggiungi sorgente → \<Nessuno\>** e scrivi:
   ```
   https://mariorascato-create.github.io/kodi-tvfilmliberi/
   ```
   Come nome metti `tvliberi` e premi OK.
4. ⚙️ **Impostazioni → Addon → Installa da file zip → tvliberi → repository.tvfilmliberi.zip**.
5. **Installa da repository → Repository TV e Film Liberi → Addon video → TV e Film Liberi → Installa**.
6. Trovi l'addon in **Addon → Addon video**. Gli aggiornamenti arrivano in automatico.

### Consigli

- Installa anche **InputStream Adaptive** (Addon → Installa da repository → Kodi Add-on repository → Addon VideoPlayer InputStream) per una riproduzione più stabile dei canali.
- Per la sezione *Scopri film* serve una chiave **gratuita** di [TMDB](https://www.themoviedb.org/settings/api); l'addon te la chiede al primo accesso.
- Alcuni canali (Rai, Mediaset) sono visibili solo dall'Italia.
- Da *Strumenti → Verifica canali* l'addon controlla quali canali trasmettono e li segna con un pallino verde.

## Fonti

| Sezione | Fonte |
| --- | --- |
| TV | [iptv-org/iptv](https://github.com/iptv-org/iptv), [Free-TV/IPTV](https://github.com/Free-TV/IPTV), liste M3U personali |
| Film | [Internet Archive](https://archive.org/details/feature_films) |
| Catalogo e piattaforme | [TMDB](https://www.themoviedb.org) · dati piattaforme JustWatch |
| Anime | Canali YouTube ufficiali tramite l'addon YouTube di Kodi |

L'addon non ospita contenuti e usa solo flussi pubblici gratuiti, opere di pubblico dominio e canali ufficiali.

## Sviluppo

```
python3 build.py   # rigenera repo/ e repository.tvfilmliberi.zip
```
Per pubblicare un aggiornamento aumenta `version` in `plugin.video.tvfilmliberi/addon.xml`, esegui `build.py` e fai push.
