# Installing Orbita

[Italiano](INSTALL.it.md)

**Installing an operating system can erase a disk. Back up first.** Running Orbita from a USB stick is safe: it changes nothing until you open the installer.

## 1. Get the image

GitHub does not accept files over 2 GB, so the image comes in parts. Download every `.part-…` file and `SHA256SUMS` from the [latest release](../../../releases/latest) into one folder, then join them there. Replace `VERSION` with the number you downloaded.

**Linux and macOS**

```bash
cat orbita-os-VERSION-amd64.iso.part-* > orbita-os-VERSION-amd64.iso
```

```bash
shasum -a 256 -c SHA256SUMS
```

**Windows** (Command Prompt)

```bat
copy /b orbita-os-VERSION-amd64.iso.part-aa+orbita-os-VERSION-amd64.iso.part-ab orbita-os-VERSION-amd64.iso
certutil -hashfile orbita-os-VERSION-amd64.iso SHA256
```

The code must be the same as the one in `SHA256SUMS`. If it is not, download the parts again.

## 2. Write it to a USB stick

Use a stick of 4 GB or more. **Everything on it will be erased.** [balenaEtcher](https://etcher.balena.io) works on every system; with Rufus, choose *DD image* when it asks.

## 3. Start from it

Restart and open the boot menu: usually `F12`, `F11`, `F8` or `Esc` on a PC, the `Option` key on an Intel Mac. Choose the USB stick.

The menu starts Orbita by itself after six seconds. The live session never asks for a password and changes nothing on the disk.

Check the Wi-Fi, the sound and the screen before going on.

## 4. Install

Click the first icon in the dock, the white disk: *Install Orbita*. It works without internet too, and takes about five minutes.

- **Erase disk** gives the whole disk to Orbita.
- **Replace a partition** keeps the rest. Look at the name and the size twice before confirming.

At the first start Orbita asks for language, keyboard, Wi-Fi and your name.

## In a virtual machine

Give it 4 GB of memory, two processors and **3D acceleration**: Hyprland needs it.

- **QEMU on Linux**: `qemu-system-x86_64 -enable-kvm -m 4096 -smp 2 -device virtio-vga-gl -display gtk,gl=on -cdrom orbita-os-VERSION-amd64.iso`
- **VirtualBox**: graphics controller VMSVGA, 128 MB of video memory, 3D acceleration on.
- **UTM on Apple silicon**: build the `arm64` image with `./build-docker.sh arm64`, then *Virtualize → Linux*.

## Updating

Orbita tells you when there is a new version. From the terminal:

```bash
orbita-aggiorna installa
```

`orbita-aggiorna indietro` returns to the version you had before.

## If something goes wrong

| What you see | What to do |
|---|---|
| Black screen in a virtual machine | 3D acceleration is off, or the virtual graphics card has less than 64 MB of memory |
| No bar, no widgets | Open a terminal with `Super+Enter` and run `qs -c orbita`: the errors appear there |
| No Wi-Fi on an old Mac | Use a cable or your phone over USB for the first update |

Still stuck? [Open an issue](../../../issues) with your computer model and what you see.
