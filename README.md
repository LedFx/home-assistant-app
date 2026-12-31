# LedFx for Home Assistant

[LedFx](https://github.com/LedFx/LedFx) makes your LED lights move with your music: WLED, Hue,
Nanoleaf, LIFX and many others. This app (add-on) runs it in Home Assistant.

- LedFx's page is in Home Assistant's sidebar, at home and away.
- LedFx hears what Music Assistant plays. You don't need a sound card.
- With LedFx's integration, your lights and scenes are in Home Assistant too. You don't need an
  MQTT broker.

## Install it

**For now, this app contains a release candidate of LedFx 3.0.0**, so back up Home Assistant
first.
The finished version will arrive as an update.
[Tell us how it goes](https://github.com/LedFx/LedFx/issues/2881), especially on a Raspberry Pi
or with a sound card.

1. Add this repository to your Home Assistant:

   [![Add app repository to My Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FLedFx%2Fhome-assistant-app)

   Or open **Settings > Apps > App store**, choose **Repositories** in the menu at the top
   right, and add `https://github.com/LedFx/home-assistant-app`.
2. Install **LedFx**, start it, and switch on **Show in sidebar**.
3. For your lights and scenes in Home Assistant, install
   [LedFx's integration](ledfx/DOCS.md#lights-and-scenes-in-home-assistant) too.

[How to use it](ledfx/DOCS.md), and how to
[move from another LedFx app](ledfx/DOCS.md#coming-from-another-ledfx-app).

## What it needs

- Home Assistant OS on a 64-bit computer: Intel, AMD or ARM, such as a Raspberry Pi 4 or 5.
- About 250 MB of memory.
- In a virtual machine on Intel or AMD, the processor type `host` (in Proxmox: **Hardware >
  Processors > Type**). LedFx doesn't start on the older type that some use, such as `kvm64`.

## Help

If something is wrong, see
[what helps, and where to report it](ledfx/DOCS.md#when-something-is-wrong). To work on the app, read [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[GNU General Public License, version 3](LICENSE), like LedFx itself.
