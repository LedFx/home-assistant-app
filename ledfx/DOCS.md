# LedFx

## First steps

1. Start the app and open **LedFx** in the sidebar.
2. LedFx lists the lights that it finds on your network. Add yours.
3. Play some music, and give a light an effect.
4. To use your lights and scenes in Home Assistant, install LedFx's integration: see below.

## Sound

**With Music Assistant,** you don't need a sound card. If the app finds one Music Assistant when
it starts for the first time, LedFx takes its sound from there. In Music Assistant, LedFx is a
player called "LedFx": play to it, or group it with your speakers. If Music Assistant asks
whether to trust the new player, say yes.

If you installed Music Assistant later, restart this app so that it looks again. After a minute,
it takes the sound from there, unless you've chosen another sound input in LedFx or LedFx hears
something in that time. If you have more than one Music Assistant, add yours on LedFx's **Audio**
page: LedFx finds it there.

**With a sound card or a microphone** on the computer that runs Home Assistant, choose the
input under **Audio** on this app's **Configuration** tab. Then choose **default** on
LedFx's **Audio** page.

## Lights and scenes in Home Assistant

Install LedFx's integration. It needs Home Assistant 2026.11 or newer, but no MQTT broker, and
you don't have to enter an address or a password.

1. Open [the integration](https://github.com/LedFx/home-assistant-integration) in your Home
   Assistant's Marketplace:

   [![Open LedFx's integration on My Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=LedFx&repository=home-assistant-integration&category=integration)

   If your Marketplace doesn't list it yet, connect a GitHub account when it asks you to, then
   open the link again and add it.
2. Press **Install**. The setup opens automatically.
3. Choose **Use the app** and confirm.

If you closed the setup, open **Settings > Devices & services**, press **Add integration**
and choose **LedFx**.

Before you uninstall this app, delete **LedFx** under **Settings > Devices & services**.
Otherwise, its lights stay in Home Assistant.

### Through MQTT instead

**Most people don't need this.** It's for a Home Assistant older than 2026.11, or if you'd rather
use MQTT. It shows less than the integration: no gradients, playlists or song, for example.
**Only use one of the two,** or each light appears twice.

1. Install an MQTT broker, such as the **Mosquitto broker** app, and set up Home Assistant's
   **MQTT** integration.
2. If you have LedFx's integration, delete **LedFx** under **Settings > Devices & services**.
3. On this app's **Configuration** tab, switch on **Show unused optional configuration options**,
   then **Connect through MQTT, without LedFx's integration**. Save, and restart the app.

LedFx gets the address and the password from Home Assistant.

- **Up to 3.0.0rc2.1, the app did this automatically** if there was a broker. If you have such a
  connection, it stays. To change to the integration, just install it: its setup removes the
  MQTT connection.
- **If you change or delete the connection on LedFx's page,** this app leaves it that way. To get
  a new one, switch the option off, restart the app, switch it on and restart the app again.
- **Before you uninstall this app,** switch the option off and restart the app. Otherwise, its
  lights stay in Home Assistant.

## Who gets in

LedFx has no login of its own. Its page only opens inside Home Assistant, and only for
administrators. So everything that protects Home Assistant protects LedFx too: the login and
its second factor, HTTPS, and Home Assistant Link (formerly Nabu Casa's remote access) with
the client certificates that you can require there. There's no other way in from your network
unless you open the port below. On the same computer, other apps that use its network, such as
Music Assistant, can reach LedFx too.

Inside the app, LedFx runs without the rights of an administrator, and AppArmor limits which
files it can open.

## Privacy

LedFx only sends crash reports if you allow it. It asks on its **Lights** page, and you can
change your answer under **Settings > Crash reports**. A report says where in the code something
went wrong, without names, addresses or settings.

This app switches off LedFx's own search for new versions, as Home Assistant tells you about
updates. [Privacy](https://docs.ledfx.app/en/latest/privacy.html) lists everything that LedFx
can send.

## Options

- **Connect through MQTT, without LedFx's integration**: see
  [above](#through-mqtt-instead). Most people don't need it.
- **Log level**: only choose "debug" to track down a problem.

## A phone app, or a script

You don't need an open port for the page in the sidebar, at home or away. You only need one for
a phone app, another integration or a script that talks to LedFx directly:

1. On this app's **Configuration** tab, go to **Network** and switch on **Show disabled
   ports**.
2. Enter `8888`, save, and restart the app.

LedFx is then at `http://<address of Home Assistant>:8888`. **This port has no login, and
neither Home Assistant nor Link protects it: everybody on your network can use LedFx through
it.** To close it again, empty the field and restart the app.

## Settings and backups

LedFx keeps its settings in this app's own folder, `app_configs/…_ledfx`, which you can open
with the Samba or the Terminal app. Home Assistant's backups include it. If you uninstall the
app, Home Assistant keeps the folder unless you choose to delete it, and LedFx uses it again if
you reinstall the app.

**That folder contains passwords and keys,** such as those for the MQTT broker and a Hue
bridge. Don't share it, or a backup, with anyone.

## Coming from another LedFx app

First, save your settings in the old app:

- **Export them.** Open the old LedFx, go to its settings and export the configuration.
- **Or copy them.** If the old app keeps `config.json` in a folder that you can open with Samba
  (`app_configs` or `addon_configs`), copy that file.

The file may contain passwords.

Then:

1. **Stop the old app,** and switch off its **Start on boot**. If two LedFx run at once, both
   send to the same lights.
2. Install this app and start it.
3. On LedFx's page, open **Settings** and import the file. Or stop this app, put the
   file into its folder as `config.json`, and start it.
4. Check your lights, and the sound on the **Audio** page.
5. The old settings may include an MQTT connection to Home Assistant, and that one stays. If you
   install LedFx's integration, its setup removes it. You can also delete it on LedFx's
   **Settings** page, under **Integrations**.
6. Uninstall the old app once everything works.

Pictures that you uploaded to the old LedFx aren't in the export. They're in the
`assets` folder next to its `config.json`: copy that too, then restart this app.

If phone apps or integrations used the old app's port 8888, open it here too: see
**A phone app, or a script** above.

## When something is wrong

- **The app doesn't start:** look at its **Log** tab. "Failed to create HTTP server at
  port 8888" means that another program, often another LedFx, is using that port. Stop it, or
  enter another number under **Network**.
- **The log says "LedFx needs a newer processor":** your virtual machine shows Home
  Assistant an older processor than the computer really has. Set its type to `host`, in Proxmox
  under **Hardware > Processors > Type**. Then shut the virtual machine down and start it
  again: restarting from Home Assistant isn't enough. If you don't use a virtual machine, the
  computer is too old for LedFx.
- **No lights are found:** they have to be on the same network as Home Assistant.
- **LedFx's lights aren't in Home Assistant:** install
  [LedFx's integration](#lights-and-scenes-in-home-assistant).
- **Each light is in Home Assistant twice:** LedFx is connected through MQTT too. Open
  **Settings**, then **Repairs**, and choose what to keep.
- **The effects don't move with the music:** check what LedFx hears on its **Audio**
  page.

**To report a problem,** open **Settings > About** on LedFx's page. **File for a report** makes a
file with the log and your settings, without passwords and keys. Look through it, then press
**Report a problem** and add the file. If LedFx doesn't start, open
[an issue](https://github.com/LedFx/LedFx/issues/new?template=bug_report.yml) and add what the
app's **Log** tab says. Nothing is removed from that text automatically, so take out names,
addresses and passwords first.
