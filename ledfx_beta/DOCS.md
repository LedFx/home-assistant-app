# LedFx

## First steps

1. Start the app and open **LedFx** in the sidebar.
2. LedFx lists the lights that it finds in your network. Add yours.
3. Play some music, and give a light an effect.

## Sound

**With Music Assistant**, you need no sound card. When the app starts for the first time
and finds one Music Assistant, LedFx takes its sound from there. In Music Assistant,
LedFx is a player with the name "LedFx": play to it, or group it with your speakers. If
Music Assistant asks whether to trust the new player, say yes.

If you installed Music Assistant later, restart this app. It then looks again, and takes
the sound from there after a minute, unless you chose another sound in LedFx or LedFx
hears something in that time. If you have more than one, add yours on LedFx's **Audio**
page: LedFx finds it there.

**With a sound card or a microphone** on the computer that runs Home Assistant, choose the
input under **Audio** on this app's **Configuration** tab. Then choose **default** on
LedFx's **Audio** page.

## Lights and scenes in Home Assistant

There are two ways. LedFx connects itself in both: you type no address and no password.

**With LedFx's own integration.** It needs Home Assistant 2026.11 or newer, and no broker. It
ends the connection through MQTT, so that no light is there twice.

1. Open [the integration](https://github.com/LedFx/home-assistant-integration) in the
   Marketplace of your Home Assistant:

   [![Open LedFx's integration on My Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=LedFx&repository=home-assistant-integration&category=integration)

   If your Marketplace doesn't know it yet, it asks you to connect a GitHub account. Then
   open the link again, and add it.
2. Select **Install**. The setup opens by itself.
3. Choose **Use the app** and confirm.

If you closed the setup, open **Settings > Devices & services**, select **Add integration**
and choose **LedFx**.

**With MQTT.** Install an MQTT broker, such as the **Mosquitto broker** app, and set up Home
Assistant's **MQTT** integration. Restart LedFx. Its lights and scenes then appear in Home
Assistant.

To go back from the integration to MQTT, delete **LedFx** under **Settings > Devices &
services**. Then get a new connection as below.

Before you uninstall this app, delete **LedFx** under **Settings > Devices & services**, or
with MQTT turn **Show lights and scenes in Home Assistant** off and restart the app. Its
lights stay in Home Assistant otherwise.

If you change or delete the connection on LedFx's page, this app leaves it as you made
it. To get a new one, turn **Show lights and scenes in Home Assistant** off, restart the
app, turn it on and restart it again.

## Who gets in

LedFx has no login of its own. Its page opens only inside Home Assistant, and only for
administrators. So everything that guards Home Assistant guards LedFx too: the login and
its second factor, HTTPS, and Home Assistant Link (before: Nabu Casa's remote access) with
the client certificates that you can require there. From your network there is no other
way in, unless you open the port below. On the same computer, other apps that use its
network, as Music Assistant does, can reach LedFx too.

## Options

- **Show lights and scenes in Home Assistant**: see above.
- **What the log tells**: "debug" only to look for a fault.

## A phone app, or a script

The page in the sidebar needs no open port, at home or away. A phone app, another
integration or a script that talks to LedFx directly does:

1. On this app's **Configuration** tab, go to **Network** and turn on **Show disabled
   ports**.
2. Type `8888`, save, and restart the app.

LedFx is then at `http://<address of Home Assistant>:8888`. **This port has no login, and
neither Home Assistant's nor Link's protection covers it: everybody in your network can use
LedFx through it.** To close it again, empty the field and restart the app.

## Settings and backups

LedFx keeps its settings in this app's own folder: `app_configs/…_ledfx`, which you see
with the Samba or the Terminal app. Home Assistant's backups have it. If you uninstall the app,
Home Assistant keeps the folder unless you choose to delete it, and a new installation goes on
with it.

**That folder holds passwords and keys**, such as those of the MQTT broker and of a Hue
bridge. Don't share it, or a backup, with others.

## Coming from another LedFx app

First, in the old app, save your settings:

- **Export.** Open the old LedFx, go to its settings and export the configuration.
- **Or copy.** If the old app keeps `config.json` in a folder that you see with Samba
  (`app_configs` or `addon_configs`), copy that file.

The file can have passwords in it.

Then:

1. **Stop the old app**, and turn off its **Start on boot**. Two LedFx at once send
   to the same lights.
2. Install this app and start it.
3. On LedFx's page, open **Settings** and import the file. Or stop this app, put the
   file into its folder as `config.json`, and start it.
4. Look at your lights, and at the sound on the **Audio** page.
5. The old settings can have a connection to Home Assistant of their own, and that one
   stays. If it doesn't work, delete it on LedFx's **Settings** page, under
   **Integrations**. Then turn **Show lights and scenes in Home Assistant** off and on again as above.
6. Uninstall the old app when all is well.

Pictures that you uploaded to the old LedFx aren't in the export. They are in the
`assets` folder beside its `config.json`: copy that too.

Phone apps and integrations that used the old app's port 8888 need it here too: see
**A phone app, or a script** above.

## LedFx and LedFx (beta)

There are two apps. **LedFx** gets finished versions only. **LedFx (beta)** gets the candidates
before them too, for people who want to try what is new. Let only one of them run, or both send
to the same lights.

Each has its own settings. To change from one to the other, make a backup of Home Assistant,
and go on as in **Coming from another LedFx app** above. After the import, restart the new
app. LedFx's integration then goes on with it, and your lights keep their names. If Home
Assistant offers a new LedFx before that, leave it.

From a candidate back to the finished version, import the settings that you exported before:
an older LedFx can't always read those of a newer one.

## When something is wrong

- **The app doesn't start:** look at its **Log** tab. "Failed to create HTTP server at
  port 8888" means that another program, often another LedFx, has that port: stop it, or
  type another number under **Network**.
- **The log says "LedFx needs a newer processor":** your virtual machine shows Home
  Assistant an older processor than the computer has. Set its type to `host`, in Proxmox
  under **Hardware > Processors > Type**. Then shut the virtual machine down and start it
  again: a restart from Home Assistant isn't enough. Without a virtual machine, the
  computer is too old for LedFx.
- **No lights are found:** they have to be in the same network as Home Assistant.
- **The effects don't move with the music:** look at what LedFx hears on its **Audio**
  page.

**To tell us about a fault,** open **Settings > About** on LedFx's page. **File for a report**
makes a file with the log and your settings, without passwords and keys. Look through it, then
press **Report a problem** and add it. If LedFx doesn't start, open
[an issue](https://github.com/LedFx/LedFx/issues/new?template=bug_report.yml) and add what the
app's **Log** tab says. Nothing is taken out of that text, so remove names, addresses and
passwords first.
