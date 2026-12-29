# Made by others

Orbita's own code and artwork are under the [GPL-3.0](LICENSE). These parts keep their licences.

| What | Where | Licence |
|---|---|---|
| hyprbars, from [hyprland-plugins](https://github.com/hyprwm/hyprland-plugins), with the changes in `strumenti/barre/orbita.patch` | `usr/lib/orbita/hyprbars/` | BSD-3-Clause |
| Audio driver for Macs with the Cirrus CS8409 chip, [snd_hda_macbookpro](https://github.com/davidjo/snd_hda_macbookpro) | `usr/lib/orbita/audio-mac/driver/` | GPL-2.0 |
| Roboto Flex, Google | `usr/share/fonts/truetype/orbita-bundled/` | SIL OFL 1.1 |
| Roboto Mono, Google | same folder | Apache-2.0 |
| Bebas Neue, Ryoichi Tsunekawa | same folder | SIL OFL 1.1 |
| Manrope, Space Grotesk, Breip | `orbita-bundled/orbita/` | SIL OFL 1.1 |
| [Orca](https://orca.gnome.org) screen reader, Speech Dispatcher and eSpeak NG | not included: installed from Debian the first time you turn the screen reader on | LGPL-2.1+, GPL-2.0+ and GPL-3.0+ |
| Space photographs in Cometa | `usr/share/cometa/sfondi/` | NASA, ESA, CSA, STScI. Credits for each one in `crediti.json` |

The package for M1 and M2 Macs also downloads the kernel and U-Boot from the [Debian Bananas team](https://wiki.debian.org/Teams/Bananas), and `installa-mac.sh` runs the [Asahi Linux installer](https://github.com/AsahiLinux/asahi-installer) (MIT) from its own site.

The [package archive](docs/PACKAGES.md) carries unmodified Debian builds of Hyprland, Quickshell and their libraries (BSD-3-Clause, LGPL-3.0 and MIT, among others). Their exact versions are in `pacchetti/base.lista`. The source of each one is on [snapshot.debian.org](https://snapshot.debian.org), and its licence is in `/usr/share/doc/PACKAGE/copyright` once installed.

If you turn on voice control, Orbita downloads two things to your home folder and checks their fingerprints: [NVIDIA Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) (CC BY 4.0), in the version converted for [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), and sherpa-onnx itself (Apache-2.0).

If you also turn on answers, it downloads and checks two more: [Qwen3.5](https://huggingface.co/Qwen) by Alibaba Cloud (Apache-2.0), in the compressed version by [Unsloth](https://huggingface.co/unsloth), and [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT), which runs it on this computer.

Online brains are off until the user adds their own key. They are independent services, not part of Orbita and not affiliated with it: [Groq](https://groq.com), [SambaNova](https://sambanova.ai), [OpenRouter](https://openrouter.ai) and [Cerebras](https://www.cerebras.ai). When they are on, questions, tasks, relevant memories and the contents of the window in use are sent to the one that answers, under its own terms.

“Orbita's brain” needs no key and is also off until the user turns it on. Requests go through a small relay run by the author of Orbita (`site/api/astro.mjs`), then to Groq or OpenRouter, free models only. The relay stores neither questions nor answers; to count requests it keeps a one-way fingerprint of the address, which changes every day.

For presentations, documents and sheets Astro reads [Wikipedia](https://www.wikipedia.org) (CC BY-SA 4.0) and takes pictures from [Wikimedia Commons](https://commons.wikimedia.org), each with its own author and licence, written on the last slide or page. For prompts about a business it also asks [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL). The paintings in `docs/img/astro.webp` are in the public domain.

Phone alerts are off until you turn them on from your phone. Your computer sends them, encrypted, straight to the phone's own push service (Apple, Google, Mozilla or Microsoft), which delivers them and cannot read them.

The weather in the dock comes from [Open-Meteo](https://open-meteo.com) (CC BY 4.0), whose place names are from [GeoNames](https://www.geonames.org) (CC BY 4.0). Nothing is asked until you choose a city, and only the rounded coordinates of that city are sent.

Downloaded while building the image, not stored here: Debian packages, some of them from *non-free* and *non-free-firmware* (graphics, Wi-Fi and processor firmware), and Peter Lowe's list of trackers (pgl.yoyo.org).

World map in the first setup: Made with [Natural Earth](https://www.naturalearthdata.com) (public domain) and the tz database (public domain); country and city names from Unicode CLDR, © Unicode, Inc. (Unicode License).

Small site icons in `usr/share/cometa/icone/` belong to their owners and are there only to recognise the sites. Names and trademarks belong to their owners; mentioning them does not mean they endorse Orbita.
