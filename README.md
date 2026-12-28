# LedFx for Home Assistant

> **Not ready to install yet: it waits for LedFx 3.0.0.** It has run on Home Assistant
> OS 18.4 in a virtual machine (64-bit Intel), not yet in a home or on a Raspberry Pi.
> Testers are welcome in [LedFx#2881](https://github.com/LedFx/LedFx/issues/2881).

[LedFx](https://github.com/LedFx/LedFx) lets LED lights move with your music. This
repository has the app (add-on) that runs it in Home Assistant.

1. In Home Assistant, open **Settings > Apps > App store**.
2. In the menu at the top right, choose **Repositories** and add
   `https://github.com/LedFx/home-assistant-app`.
3. Install **LedFx**, start it, and turn on **Show in sidebar**.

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

CI also runs the [checks that LedFx's repositories share](https://github.com/LedFx/.github#checks),
such as zizmor's of the workflows. With [mise](https://mise.jdx.dev), `mise run check`
runs them here.

Pull requests go into main through a
[merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md):
**Merge when ready** puts one in, and it is merged once the checks pass there too.

A new LedFx comes in by itself: see `.github/workflows/release.yml`. A release pushes
its version straight to main, past the queue.

## Licence

[GNU General Public License, version 3](LICENSE), as LedFx itself.
