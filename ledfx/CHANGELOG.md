## 3.0.0rc3

- The third candidate for LedFx 3.0.0: [what is new since the second](https://github.com/LedFx/LedFx/releases/tag/v3.0.0rc3)
- LedFx now runs without the rights of an administrator inside the app, and the app can open fewer files. Your settings stay as they are.
- The app's image is signed, so that anybody can check where it comes from.
- What the app did, such as connecting to Music Assistant, is no longer a warning in the log.

## 3.0.0rc2.2

- The app no longer connects LedFx through MQTT by itself. For your lights and scenes in Home Assistant, install [LedFx's integration](https://github.com/LedFx/home-assistant-integration): it needs no broker, and can do more.
- If LedFx is connected through MQTT already, nothing changes. MQTT is still there as an option.
- LedFx itself is the same as in 3.0.0rc2.

## 3.0.0rc2.1

- If you reinstall the app and keep its settings, it no longer connects MQTT again. Before, your lights could show up twice.
- LedFx itself is the same as in 3.0.0rc2.

## 3.0.0rc2

- The second candidate for LedFx 3.0.0: [what is new since the first](https://github.com/LedFx/LedFx/releases/tag/v3.0.0rc2)
- If you install Music Assistant after LedFx, a restart of this app now finds it. That didn't work once a light had shown an effect that follows the music.
- A sound card that you use stays: for a minute after the start the app listens to it, before it looks for Music Assistant.

## 3.0.0rc1

- The first version, with the first candidate for LedFx 3.0.0: [what is new in LedFx, and what to try](https://github.com/LedFx/LedFx/releases/tag/v3.0.0rc1)
