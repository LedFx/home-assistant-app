# LedFx for Home Assistant

> **This is a release candidate** until LedFx 3.0.0 is out: nearly finished, for people who
> want to try it now. Make a backup of Home Assistant first. The next candidates and 3.0.0
> then come as updates.
>
> It has run on Home Assistant OS in virtual machines, one of them in a real home. Nobody
> has tried it yet on a Raspberry Pi, with a sound card, or through Home Assistant Link.
> Tell us how it goes in [LedFx#2881](https://github.com/LedFx/LedFx/issues/2881), also
> when everything works.

[LedFx](https://github.com/LedFx/LedFx) lets LED lights move with your music. This
repository has the app (add-on) that runs it in Home Assistant.

1. Add this repository to your Home Assistant:

   [![Add app repository to My Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FLedFx%2Fhome-assistant-app)

   Or open **Settings > Apps > App store**, choose **Repositories** in the menu at the top
   right, and add `https://github.com/LedFx/home-assistant-app`.
2. Install **LedFx**, start it, and turn on **Show in sidebar**.
3. For your lights and scenes in Home Assistant, install
   [LedFx's integration](ledfx/DOCS.md#lights-and-scenes-in-home-assistant) too.

It needs Home Assistant OS on a 64-bit computer (Intel, AMD or ARM, such as a
Raspberry Pi 4 or 5). In a virtual machine on Intel or AMD, set the type of the processor
to `host` (in Proxmox: **Hardware > Processors > Type**): LedFx doesn't start on the old
one that some show, such as `kvm64`. [What it does and how to use it](ledfx/DOCS.md)

## Working on it

With [mise](https://mise.jdx.dev) and Docker:

```shell
mise run check  # format, lint, types and workflows
mise run test
```

The tests run the app beside stand-ins for Home Assistant and Music Assistant, with a
real MQTT broker, on a Docker network without a way out. To build it on another LedFx,
add `--build-arg LEDFX_IMAGE=…` and `--build-arg LEDFX_VERSION=…`.

What AppArmor refuses the app shows only on Home Assistant OS, in the log of its host:

```shell
journalctl _TRANSPORT=audit | grep 'apparmor="DENIED"'
```

`check` runs the [checks that LedFx's repositories share](https://github.com/LedFx/.github#checks),
and Pyrefly. Each night `nightly.yml` runs the tests with LedFx's `main`, unless nothing has
changed since the last green night.

Pull requests go into main through a
[merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md):
**Merge when ready** puts one in, and it is merged once the checks pass there too.

A new LedFx comes in by itself, a candidate only when somebody starts it: see
`.github/workflows/release.yml`. A release pushes its version straight to main, past the
queue.

## Licence

[GNU General Public License, version 3](LICENSE), as LedFx itself.
