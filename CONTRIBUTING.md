# Working on the app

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

## Checks

`check` runs the [checks that LedFx's repositories share](https://github.com/LedFx/.github#checks),
and Pyrefly. Each night `nightly.yml` runs the tests with LedFx's `main`, unless nothing has
changed since the last green night.

Pull requests go into main through a
[merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md):
**Merge when ready** puts one in, and it is merged once the checks pass there too.

## Releases

A new LedFx comes in by itself, a candidate only when somebody starts it: see
`.github/workflows/release.yml`. A release pushes its version straight to main, past the
queue. The first finished version also takes the note about the candidate out of both
READMEs, and `stage: experimental` out of `ledfx/config.yaml`.
