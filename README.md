# TV e Film Liberi · addon Kodi

Addon per **Kodi 19, 20, 21 e successivi** (Fire TV Stick, Android TV, PC) con:

- **TV in diretta**: oltre 600 canali italiani gratuiti (Rai, Mediaset, La7, tematici, locali) e migliaia di canali da tutto il mondo, divisi per genere, categoria e paese. Più elenchi pubblici uniti senza doppioni, collegamenti di riserva automatici, ricerca, preferiti e **verifica dei canali funzionanti**.
- **Film gratuiti**: migliaia di film completi di pubblico dominio da Internet Archive (classici, noir, western, horror, film muti, cartoni, documentari, film in italiano) con ricerca e ordinamento.
- **Scopri film**: novità, classifiche, film al cinema, generi, **trailer** e **piattaforme italiane dove vedere ogni film** (Netflix, Prime Video, Disney+, RaiPlay, noleggio…), tramite TMDB.
- **Sempre aggiornato**: un servizio in background controlla GitHub ogni 30 minuti e ad ogni apertura dell'addon, e installa subito la nuova versione. Non resta mai la versione vecchia.
- **Scansione delle fonti**: ogni 6 ore (regolabile) l'addon scansiona tutte le liste TV e le raccolte di film e ti mostra quanti canali e film ha trovato e quanti sono nuovi. Trovi tutto in **Novità e scansione**; ogni ricerca mostra il numero di risultati.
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
6. Trovi l'addon in **Addon → Addon video**. Gli aggiornamenti si installano da soli (si può disattivare in *Impostazioni addon → Aggiornamenti e scansione*).

### Aggiornare subito una versione vecchia

Dalla 1.1.0 l'addon si aggiorna da solo. Se hai la 1.0.0: **Addon → Addon video → TV e Film Liberi → tasto menu → Informazioni → Aggiorna**, oppure reinstalla da *Installa da file zip*.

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


## Versione 1.2.0 – 28 dicembre 2026

Il menu Scopri film ora contiene:
- Ultime uscite: catalogo locale aggiornato in background; finestra mobile di 90 giorni.
- Tutte le piattaforme del paese: elenco dinamico TMDB/JustWatch, senza lista fissa.
- Scansione manuale e rapporto per piattaforma: fino a 2 pagine (40 titoli) per servizio, risultati uniti per ID TMDB e ordinati per data; le ricerche per singola piattaforma continuano sulle pagine successive.
- Ricerca per titolo: fino alle prime 5 pagine TMDB, deduplicate e ordinate per data.
- Generi italiani, locandine, dettagli e verifica aggiornata delle offerte su scheda film.

La scansione richiede una chiave TMDB valida. Non si tratta di un database statico di uscite verificate al 28/12/2026: il catalogo viene popolato sul dispositivo dalla data locale a ogni apertura e periodicamente. La disponibilità è fornita da JustWatch tramite TMDB; la qualità HD/4K, riproducibilità, abbonamento e disponibilità effettiva devono essere verificate nel servizio ufficiale. Nessuna garanzia che tutti i portali esistenti siano indicizzati. TMDB e JustWatch non forniscono in generale link diretti ai flussi.

### Pubblicazione su GitHub
Copia tutti i file del pacchetto sorgente (incluse la cartella repo/ e le cartelle degli addon) nella radice di mariorascato-create/kodi-tvfilmliberi, mantenendo .nojekyll, e pubblica su main. Verifica che GitHub Pages serva repo/addons.xml e la versione 1.2.0. Gli URL e gli identificativi addon non sono cambiati; il servizio continua a controllare lo stesso indirizzo. Per installare subito, usa lo ZIP plugin.video.tvfilmliberi-1.2.0.zip con Kodi > Installa da file zip. I test locali non includono il dispositivo Kodi né chiamate TMDB con una chiave reale.

Test locali: python3 -m unittest discover -s tests -v

## Versione 1.2.1 – ricerca per anno

Dal menu principale **Film per anno**, oppure in **Scopri film → Ricerca film per anno**, seleziona un anno recente, un decennio o inserisci direttamente un anno dal 1888 all'anno corrente. Scegli poi tutti i film, i film disponibili sulle piattaforme del paese selezionato, un genere oppure cerca un titolo di quell'anno. I risultati sono riferiti alla data di uscita primaria TMDB e sono ordinati dal più recente, con pagine successive nel catalogo. Il servizio continua a usare lo stesso indirizzo GitHub Pages. Serve la chiave TMDB già configurata.
