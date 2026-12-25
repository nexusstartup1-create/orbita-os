# Installing Orbita

[Italiano](INSTALL.it.md)

**Installing an operating system can erase a disk. Back up first.** Running Orbita from a USB stick is safe: it changes nothing until you open the installer.

On a Mac with an Apple chip, go straight to [M1 and M2](#on-a-mac-with-an-m1-or-m2-chip).

## 1. Get the image

GitHub does not accept files over 2 GB, so the image comes in parts. Download every `amd64.iso.part-…` file and `SHA256SUMS` from the [latest release](../../../releases/latest) into one folder, then join them there. Replace `VERSION` with the number you downloaded.

**Linux and macOS**

```bash
cat orbita-os-VERSION-amd64.iso.part-* > orbita-os-VERSION-amd64.iso
```

```bash
shasum -a 256 --ignore-missing -c SHA256SUMS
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

## On a Mac with an M1 or M2 chip

**This is new and has not been tried on many Macs yet. Back up first.** Orbita installs next to macOS, which stays there; you choose at start-up. The work underneath is by [Asahi Linux](https://asahilinux.org) and the [Debian Bananas team](https://wiki.debian.org/Teams/Bananas).

You need macOS 13.5 or later, 65 GB free (macOS keeps 38 of them), and an administrator password. M3 and later chips do not work yet.

1. Download `installa-mac.sh` from the [latest release](../../../releases/latest). Read it if you like: it is short.
2. Open the macOS Terminal and run it:

```bash
bash ~/Downloads/installa-mac.sh
```

3. It downloads Orbita, checks it, and opens the Asahi installer. Choose *Resize* to make room, then *Install an OS* and *Orbita OS*. Nothing on the disk changes before you confirm there.
4. Read the last screen. You shut the Mac down, wait 15 seconds, then turn it on **holding the power button** until the start-up options appear, and pick Orbita OS.
5. At the first start Orbita asks for language, keyboard, Wi-Fi, your name and a password.

To choose between macOS and Orbita, hold the power button when turning on. To remove Orbita, follow [Asahi's guide to partitions](https://asahilinux.org/docs/sw/partitioning-cheatsheet/).

Not working on these Macs yet, on any Linux: Touch ID, and external screens over USB-C on most models. Check [Asahi's list](https://asahilinux.org/docs/platform/feature-support/overview/) for yours.

## In a virtual machine

Give it 4 GB of memory, two processors and **3D acceleration**: Hyprland needs it.

- **QEMU on Linux**: `qemu-system-x86_64 -enable-kvm -m 4096 -smp 2 -device virtio-vga-gl -display gtk,gl=on -cdrom orbita-os-VERSION-amd64.iso`
- **VirtualBox**: graphics controller VMSVGA, 128 MB of video memory, 3D acceleration on.
- **UTM on Apple silicon**: use the `arm64` image, then *Virtualize → Linux*.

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
