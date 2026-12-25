# Installare Orbita

[English](INSTALL.md)

**Installare un sistema operativo può cancellare un disco. Prima fai un backup.** Provare Orbita dalla chiavetta è sicuro: non cambia niente finché non apri l'installazione.

## 1. Prendi l'immagine

GitHub non accetta file oltre i 2 GB, quindi l'immagine è divisa in parti. Scarica tutti i file `.part-…` e `SHA256SUMS` dall'[ultima versione](../../../releases/latest) nella stessa cartella, poi uniscili lì. Al posto di `VERSIONE` metti il numero che hai scaricato.

**Linux e macOS**

```bash
cat orbita-os-VERSIONE-amd64.iso.part-* > orbita-os-VERSIONE-amd64.iso
```

```bash
shasum -a 256 -c SHA256SUMS
```

**Windows** (Prompt dei comandi)

```bat
copy /b orbita-os-VERSIONE-amd64.iso.part-aa+orbita-os-VERSIONE-amd64.iso.part-ab orbita-os-VERSIONE-amd64.iso
certutil -hashfile orbita-os-VERSIONE-amd64.iso SHA256
```

Il codice deve essere uguale a quello in `SHA256SUMS`. Se non lo è, scarica di nuovo le parti.

## 2. Scrivila su una chiavetta

Da 4 GB in su. **Tutto quello che contiene verrà cancellato.** [balenaEtcher](https://etcher.balena.io) funziona su ogni sistema; con Rufus scegli *Immagine DD* quando lo chiede.

## 3. Avvia da lì

Riavvia e apri il menu di avvio: di solito `F12`, `F11`, `F8` o `Esc` su un PC, il tasto `Option` su un Mac Intel. Scegli la chiavetta.

Il menu avvia Orbita da solo dopo sei secondi. La sessione di prova non chiede mai una password e non tocca il disco. Prima di andare avanti controlla Wi-Fi, audio e schermo.

## 4. Installa

Clicca la prima icona nella barra, il disco bianco: *Installa Orbita*. Funziona anche senza internet e ci mette circa cinque minuti.

- **Cancella il disco** dà tutto il disco a Orbita.
- **Sostituisci una partizione** tiene il resto. Guarda due volte nome e dimensione prima di confermare.

Al primo avvio Orbita chiede lingua, tastiera, Wi-Fi e nome.

## In una macchina virtuale

Dalle 4 GB di memoria, due processori e l'**accelerazione 3D**: a Hyprland serve.

- **QEMU su Linux**: `qemu-system-x86_64 -enable-kvm -m 4096 -smp 2 -device virtio-vga-gl -display gtk,gl=on -cdrom orbita-os-VERSIONE-amd64.iso`
- **VirtualBox**: controller grafico VMSVGA, 128 MB di memoria video, accelerazione 3D accesa.
- **UTM sui Mac con chip Apple**: costruisci l'immagine `arm64` con `./build-docker.sh arm64`, poi *Virtualizza → Linux*.

## Aggiornare

Quando c'è una versione nuova te lo dice Orbita. Dal terminale:

```bash
orbita-aggiorna installa
```

`orbita-aggiorna indietro` torna alla versione che avevi.

## Se qualcosa non va

| Cosa vedi | Cosa fare |
|---|---|
| Schermo nero in una macchina virtuale | L'accelerazione 3D è spenta, o la scheda video finta ha meno di 64 MB di memoria |
| Niente barra né widget | Apri un terminale con `Super+Invio` e lancia `qs -c orbita`: gli errori compaiono lì |
| Niente Wi-Fi su un vecchio Mac | Per il primo aggiornamento usa un cavo o il telefono via USB |

Ancora fermo? [Apri una segnalazione](../../../issues) con il modello del computer e quello che vedi.
