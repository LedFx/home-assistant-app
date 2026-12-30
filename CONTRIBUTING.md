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

## Two apps

`ledfx` is the app that people have, and `ledfx_beta` gets the candidates. Both use the same
image, which is built from `ledfx`. Change what they share in `ledfx`, then copy it with
`mise run beta`: a test looks that it is the same.

## Checks

`check` runs the [checks that LedFx's repositories share](https://github.com/LedFx/.github#checks),
and Pyrefly. Each night `nightly.yml` runs the tests with LedFx's `main`, unless nothing has
changed since the last green night.

Pull requests go into main through a
[merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md):
**Merge when ready** puts one in, and it is merged once the checks pass there too.

## Releases

A finished LedFx comes in by itself, and goes to both apps. A candidate comes only when
somebody starts it, and goes to the beta: see `.github/workflows/release.yml`. A release
pushes its version straight to main, past the queue.

A change to the app alone gets a fourth number, such as 3.0.0.1. Write what it brings into
`CHANGELOG.md` of each app that gets it, before the release.
