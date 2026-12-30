# LedFx for Home Assistant

[LedFx](https://github.com/LedFx/LedFx) lets your LED lights move with your music: WLED, Hue,
Nanoleaf, LIFX and many others. This app (add-on) runs it in Home Assistant.

- LedFx's page is in Home Assistant's sidebar, at home and away.
- It hears what Music Assistant plays. You need no sound card.
- With LedFx's integration, your lights and scenes are in Home Assistant too. You need no MQTT
  broker.

## Install it

**For now it has a candidate of LedFx 3.0.0**, so make a backup of Home Assistant first.
The finished version comes as an update.
[Tell us how it goes](https://github.com/LedFx/LedFx/issues/2881), above all on a Raspberry Pi
or with a sound card.

1. Add this repository to your Home Assistant:

   [![Add app repository to My Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FLedFx%2Fhome-assistant-app)

   Or open **Settings > Apps > App store**, choose **Repositories** in the menu at the top
   right, and add `https://github.com/LedFx/home-assistant-app`.
2. Install **LedFx**, start it, and turn on **Show in sidebar**.
3. For your lights and scenes in Home Assistant, install
   [LedFx's integration](ledfx/DOCS.md#lights-and-scenes-in-home-assistant) too.

[How to use it](ledfx/DOCS.md), also if you [come from another LedFx
app](ledfx/DOCS.md#coming-from-another-ledfx-app).

## What it needs

- Home Assistant OS on a 64-bit computer: Intel, AMD or ARM, such as a Raspberry Pi 4 or 5.
- About 250 MB of memory.
- In a virtual machine on Intel or AMD, the processor type `host` (in Proxmox: **Hardware >
  Processors > Type**). LedFx doesn't start on the old one that some show, such as `kvm64`.

## Help

Something is wrong? See [what helps, and where to tell us](ledfx/DOCS.md#when-something-is-wrong).
To work on the app, read [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[GNU General Public License, version 3](LICENSE), as LedFx itself.
