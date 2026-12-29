<div align="center">

<img src="docs/img/apertura.webp" alt="Orbita OS: a star boiling in ASCII while a planet crosses in front of it" width="100%">

<br>

**A Linux desktop that feels like a place.**<br>
Debian underneath, Hyprland for the windows, and a shell drawn from scratch on top.

[**Website**](https://orbita-os-lac.vercel.app/) &nbsp;·&nbsp; [**Download**](../../releases/latest) &nbsp;·&nbsp; [Install guide](docs/INSTALL.md) &nbsp;·&nbsp; [Contribute](CONTRIBUTING.md) &nbsp;·&nbsp; [Italiano](README.it.md)

</div>

<br>

**[▶ Watch the film](site/media/orbita-os.mp4)**: the whole system in a hundred seconds, with sound.

That star is what the terminal really draws. It is the `pianeta` command: a star, a planet and its shadow, computed in 3D once and turned into characters on every frame.

<img src="docs/img/scene.webp" alt="The four scenes of the pianeta command: transit, sunrise from orbit, the ringed giant, close to the star" width="100%">

Open the terminal and it greets you. Type `pianeta` for full screen, then use the arrow keys to travel and `+` `-` to get closer.

## The desktop

<img src="docs/img/desktop.webp" alt="The Orbita desktop with the terminal open" width="100%">

The bar, the launcher, the widgets, the notifications, the lock screen and the first-run setup are one piece of QML. Nothing is a theme over something else.

<table>
<tr>
<td width="50%"><img src="docs/img/lock.webp" alt="Lock screen with a small rotating planet"><br><b>Lock screen.</b> A small world keeps turning while you are away.</td>
<td width="50%"><img src="docs/img/hello.webp" alt="First run setup saying hello"><br><b>First run.</b> Language, keyboard, Wi-Fi, your name. Then it is yours.</td>
</tr>
<tr>
<td><img src="docs/img/quick.webp" alt="Quick settings panel"><br><b>Quick settings.</b> Wi-Fi, Bluetooth, firewall, VPN, light and sound.</td>
<td><img src="docs/img/modes.webp" alt="Modes panel in rest mode"><br><b>Modes.</b> Silence, work, rest, cinema, gaming. Each one changes the whole desktop.</td>
</tr>
</table>

## Meet Astro

Hold Super+D and talk. Astro opens apps, works inside them, answers questions, and takes on whole jobs:

- **"Create a presentation about Napoleon."** Astro reads up on the topic, picks captioned pictures from Wikimedia Commons, adds real charts and key dates when there are some, designs each slide in one of four styles, animates it, writes speaker notes and opens it all, editable, with every source and photo credit on the last page.
- **"Write a report on photosynthesis for school."** A document laid out like a magazine, with a cover, a table of contents, footnotes and sources. Letters too.
- **"Make an Excel sheet with the population of the Italian regions."** It finds the table, writes the formulas and builds a dashboard with key figures and a chart. Household budgets, quotes, work hours and loans too.
- **"Write a prompt for Claude to build a website for the restaurant Brandi in Naples."** Astro searches the web, reads the restaurant's own site, collects address, phone and history with their sources, lists what is missing, and leaves the prompt in Claude for you to send.

<img src="docs/img/astro.webp" alt="The same presentation about Napoleon in the four styles Astro can use: Orbita, magazine, poster and night" width="100%">

One sentence is enough for a presentation like these. Say "in poster style" to choose the look yourself. The speech recognition and the language model run on your computer: no account, no subscription, no voice in the cloud. Only the words to search for go out. Every line is checked against the sentence it came from, and numbers or names that are not there are thrown away. It is a small model, so read things through before you present them.

Astro is a notch: it peeks out from the top edge when you call it, opens while it listens and widens to answer. At the bottom, black melts into liquid glass that ripples with your voice. A small Hyprland plugin draws it, and the glass bends what is really behind, windows included.

## Updates take off

<img src="docs/img/updates.webp" alt="The update window: a rocket flying past a ringed planet at 50%" width="100%">

Each step of the installation is a stop on the route. Behind the rocket:

- every release is **signed**, and Orbita refuses anything whose signature or checksum does not match;
- your current version is **set aside first**;
- if the new desktop does not start, the old one **comes back by itself**.

## What is inside

| | |
|---|---|
| **Cometa** | A Chromium-based browser that opens each page as a card, blocks trackers and has a separate window over the Tor network |
| **Astro** | Hold Super+D and say what to do, inside apps too and several things at once ("open Calculator and do two times three", "run a random command in the terminal", "search Cometa for quick recipes"), or Super+Shift+D to dictate into any app. English and Italian. Recognition runs on the computer and needs one 510 MB download |
| **Security** | A page in Settings says in plain words what is wrong and fixes it with one click. Astro runs its commands in a closed room, with no network and no view of passwords and keys. |
| **Liquid glass wallpapers** | Horizons, Encounter and Blade of light: two worlds brushing past each other, in 4K, by day and by night. |
| **Astro, your secretary** | Tell it your job and it adapts. It keeps appointments and reminders, finds and reads your files, prepares tables and documents. For long jobs it makes a plan and checks the result: they work best with an online brain, which you choose to turn on. Before paying, sending, deleting or running a risky command it always asks |
| **Office** | Write, Sheets and Present: documents, spreadsheets and slides with Orbita's own interface on the LibreOffice engine. Designed pages, four complete styles, animations, photos inside shapes, one-click dashboards. They open and save Word, Excel and PowerPoint files, and save by themselves |
| **Mente** | Linked pages, lists, tables and boards, in readable `.md` files. And a brain to explore: every page is a star around a ring of light computed with real black-hole physics |
| **Restore points** | The whole system as it was: programs, kernel and settings. Three seconds to make one, no doubled space, and you can go back even when the desktop no longer starts |
| **Accessibility** | High contrast, magnifier, reduced motion, screen reader (Orca) and apps that work with the keyboard alone |
| **Orbita apps** | Files, Notes, Images, Calculator, Settings, Projects, screenshots with annotations, clipboard history, backup |
| **Apps for everyone** | Flathub in the dock, or `installa gimp` in the terminal. Windows programs open through Wine |
| **For developers** | Docker that starts only when you use it, git, ripgrep, fzf, zoxide, lazygit, direnv. VS Code is one click away |
| **Languages** | 7 complete, 44 more with everything you see every day, and keyboards and dates for almost 300 |

### Commands worth typing

Press `Ctrl+O` in the terminal to search them all.

| Command | What it does |
|---|---|
| `pianeta` | The star. Go look at it |
| `luna` | Tonight's moon, in characters |
| `cruscotto` | Processor, memory, disk and network, live |
| `spazio` | What is filling your disk |
| `scudo` | How safe this computer is, with a score and what to fix |
| `controlla file.pdf` | Checks a file or a link *before* you open it |
| `gabbia ./program` | Runs a program without network and without your files |
| `password` | Is it strong? Has it already leaked? Or make a new one |
| `pulisci photo.jpg` | Removes location, author and dates |

The command names are Italian, and so is most of their output. [Translating them](CONTRIBUTING.md#translations) is a great first contribution.

> The security tools explain and protect. Use the scanning ones only on systems that are yours or that you have written permission to test.

## Try it

You need a 64-bit PC or an Intel Mac, 4 GB of memory and a graphics card with OpenGL. Macs with an **M1 or M2** chip have [their own installer](docs/INSTALL.md#on-a-mac-with-an-m1-or-m2-chip), still experimental.

1. Get the image from the [latest release](../../releases/latest) and [put it back together](docs/INSTALL.md#1-get-the-image).
2. Write it to a USB stick, or [open it in a virtual machine](docs/INSTALL.md#in-a-virtual-machine).
3. Start from it. Orbita runs from the stick and **touches nothing on your disk** until you choose *Install Orbita*.

| Keys | |
|---|---|
| `Super` (⌘ on Macs, ⊞ on other keyboards) | Launcher: apps, files, sums, commands |
| `Super` `Enter` | Terminal |
| `Super` `Tab` | All the workspaces |
| `Super` `N` | Quick settings |
| `Super` `←` `→` | Snap a window to a side |
| `Super` `C` / `Super` `V` | Copy and paste, in the terminal too |
| `Super` `Shift` `V` | Clipboard history |
| `Super` `L` | Lock |

## Build it yourself

With Docker, on macOS, Windows (WSL) or Linux:

```bash
git clone https://github.com/nexusstartup1-create/orbita-os.git
cd orbita-os
./build-docker.sh amd64     # or arm64, for virtual machines on Apple silicon
mac/costruisci.sh           # after arm64: the package for M1 and M2 Macs
```

It downloads about 2 GB of packages and leaves an `.iso` in the folder. Orbita installs as its own packages, with Hyprland and Quickshell held at the versions it was tested with: [how it works](docs/PACKAGES.md).

```
config/includes.chroot/     the files that end up in the system
  etc/skel/.config/quickshell/orbita/    the shell (QML)
  usr/lib/orbita/                        apps, commands, security tools
  usr/lib/cometa/                        the browser
pacchetti/                  how those files become Orbita's own packages and signed archive
config/package-lists/       Debian packages
config/hooks/               steps run while building the image
strumenti/                  what draws the icons, the 3D objects, the films, the sounds
prove/                      tests that click on a real desktop, inside a container
mac/                        the package for M1 and M2 Macs
aggiornamento/              signed updates
site/                       the website, live at orbita-os-lac.vercel.app
```

The 3D objects, the icons and the films are made by code. If you want a different star, change `strumenti/film-stella.py` and render it.

## Where it stands

Orbita is young. It is used every day on an Intel iMac and tested in virtual machines; other hardware is new territory, and [reports](../../issues) are welcome. Try it from a USB stick before you install it, and keep a backup.

## Licence

Orbita is free software under the [GPL-3.0](LICENSE). Fonts, photographs and drivers made by others keep their own licences: see [THIRD_PARTY.md](THIRD_PARTY.md). Orbita is not affiliated with Debian or Hyprland.
