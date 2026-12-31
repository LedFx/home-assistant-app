# Working on the app

With [mise](https://mise.jdx.dev) and Docker:

```shell
mise run check  # format, lint, types and workflows
mise run test
```

The tests run the app alongside stand-ins for Home Assistant and Music Assistant, with a
real MQTT broker, on a Docker network that can't reach anything else. To build it with another
LedFx, add `--build-arg LEDFX_IMAGE=…` and `--build-arg LEDFX_VERSION=…`.

On GitHub, the tests also use the app's AppArmor profile. On Home Assistant OS, what it blocks is
in the host's log:

```shell
journalctl _TRANSPORT=audit | grep 'apparmor="DENIED"'
```

## Checks

`check` runs the [checks that LedFx's repositories share](https://github.com/LedFx/.github#checks),
and Pyrefly. Each night, `nightly.yml` runs the tests with LedFx's `main`, unless nothing has
changed since the last green night.

Pull requests go into `main` through a
[merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md):
press **Merge when ready**, and it's merged once the checks pass there too.

## Releases

A new version of LedFx is released here automatically, but a release candidate only when
somebody starts it: see `.github/workflows/release.yml`. A release pushes its version straight
to `main`, past the queue.
