# Contributing

Bug reports, translations, tests on other hardware and code are all welcome. Issues in English or Italian are fine. Comments and names in the code are in Italian; you can write yours in English.

## Try a change quickly

You do not need to build the image to work on the shell. On an installed Orbita, edit `~/.config/quickshell/orbita/`: it reloads when you save. Then copy the change to `config/includes.chroot/etc/skel/.config/quickshell/orbita/`.

## Tests

They need Docker. The first run builds the test image.

```bash
prove/esegui.sh SOLO=dock       # one group: clic modi widget nuovi dischi dock crash primo
```

Each group opens a real desktop without a screen, moves a real pointer, and saves screenshots in `prove/uscita/`.

These need only Python 3.12 or later:

```bash
python3 -I prove/prova-pianeta.py
python3 -I prove/prova-attrezzi.py
```

## Translations

Every line of `strumenti/lingue/chiavi.txt` is an Italian text. The same line of `strumenti/lingue/CODE.txt` is its translation. Leave a line empty to fall back to English, then:

```bash
pip install PySide6
python3 strumenti/lingue.py
python3 strumenti/lingue.py cerca
```

The first command writes the files Orbita reads. The second must say that nothing is missing. The terminal commands in `usr/lib/orbita/attrezzi.py` and `usr/lib/orbita/scudo/` are not translatable yet, and making them so would be very welcome.

## Rules of the house

- The page stays calm: blue, white, a little orange, and one thing at a time.
- Nothing leaves the computer without telling the person first.
- Anything destructive asks, and can be undone.
- If you add a picture, a font or a sound, add its licence to `THIRD_PARTY.md`.

## Releases

Only the maintainer can sign updates: the private key is never in this repository. If you publish your own fork, `aggiornamento/prepara.sh` creates a key for you and puts the public half in `etc/orbita/aggiornamenti.pub`; change the address in `etc/orbita/aggiornamenti.conf` and `aggiornamento/installa.sh` too.
