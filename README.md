# LedFx for Home Assistant

> **It is new, and marked as experimental.** It has run on Home Assistant OS 18.4 in virtual
> machines, one of them in a real home. It hasn't run on a Raspberry Pi
> yet, though our automatic tests pass on an ARM computer. We haven't tried it with a real
> sound card, or with real lights that follow the music. Testers are welcome: tell us how
> it goes in [LedFx#2881](https://github.com/LedFx/LedFx/issues/2881).

[LedFx](https://github.com/LedFx/LedFx) lets LED lights move with your music. This
repository has the app (add-on) that runs it in Home Assistant.

1. Add this repository to your Home Assistant:

   [![Add app repository to My Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FLedFx%2Fhome-assistant-app)

   Or open **Settings > Apps > App store**, choose **Repositories** in the menu at the top
   right, and add `https://github.com/LedFx/home-assistant-app`.
2. Install **LedFx**, start it, and turn on **Show in sidebar**.

It needs Home Assistant OS on a 64-bit computer (Intel, AMD or ARM, such as a
Raspberry Pi 4 or 5). In a virtual machine on Intel or AMD, set the type of the processor
to `host` (in Proxmox: **Hardware > Processors > Type**): LedFx doesn't start on the old
one that some show, such as `kvm64`. [What it does and how to use it](ledfx/DOCS.md)

## Working on it

```shell
docker build -t ledfx-app:test ledfx
APP_IMAGE=ledfx-app:test uvx pytest tests
```

The tests run the app beside stand-ins for Home Assistant and Music Assistant, with a
real MQTT broker, on a Docker network without a way out. To build it on another LedFx,
add `--build-arg LEDFX_IMAGE=…` and `--build-arg LEDFX_VERSION=…`.

What AppArmor refuses the app shows only on Home Assistant OS, in the log of its host:

```shell
journalctl _TRANSPORT=audit | grep 'apparmor="DENIED"'
```

A new LedFx comes in by itself: see `.github/workflows/release.yml`.

## Licence

[GNU General Public License, version 3](LICENSE), as LedFx itself.
