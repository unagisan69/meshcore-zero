<p align="center">

  <img src="packaging/icon.png" alt="MeshCore Zero app icon" width="96">
</p>

<h1 align="center">MeshCore Zero · Cardputer &amp; Linux</h1>

<p align="center">
  Standalone LoRa messaging for Cardputer Zero and Linux/uConsole.
</p>

<p align="center">
  <a href="https://cardputer.cc/#/apps/MCZR">Cardputer app store · MCZR</a> ·
  <a href="https://github.com/unagisan69/meshcore-zero/releases/tag/linux-v1.0.10-preview.4">Linux / uConsole preview</a> ·
  <a href="https://github.com/unagisan69/meshcore-zero/releases">Releases</a> ·
  <a href="docs/user-guide.md">User guide</a> ·
  <a href="https://github.com/unagisan69/meshcore-zero/issues">Get help</a> ·
  <a href="#support-the-project">Donate</a>
</p>

MeshCore Zero runs directly on a **Cardputer Zero with an SX1262 LoRa CAP**, or a
**Linux/uConsole with a HackerGadgets AIO v2 board**. Send channel messages and DMs
without a phone, companion radio, or internet connection.

> **New: Linux / uConsole support.** The first public Linux preview includes a
> maximized desktop window, direct AIO v2 radio access, and a paired web client
> you can use from another computer or phone. Targets **ARM64 Debian 13 / Python
> 3.13**, tested on uConsole CM4. [Download the Linux preview](https://github.com/unagisan69/meshcore-zero/releases/tag/linux-v1.0.10-preview.4)
> or read the [Linux setup guide](docs/linux.md).

**Jump to:** [Screenshots](#screenshots) · [Install](#install) ·
[Linux / uConsole](#linux--uconsole-aio-v2) ·
[Getting started](#getting-started-cardputer) · [Controls](#controls) ·
[Features](#features) · [Help](#help) · [Donate](#support-the-project)

> **Status:** The Cardputer app is available in the app store; Linux/uConsole
> support is a separate preview release. US operation has been tested. Regional presets are included,
> but field testing outside the US is still pending. This README follows `main`;
> see the [release notes](https://github.com/unagisan69/meshcore-zero/releases)
> for features available in your installed version.

## Screenshots

Current app screens rendered with fictional conversations, nodes, and locations.

| One inbox for channels and DMs | Compact conversations with emoji |
| :---: | :---: |
| ![Chats showing Public, hashtag, private and direct conversations](screenshots/inbox.png) | ![Channel conversation with inline names and radio confirmation dots](screenshots/chat.png) |
| **Offline radar map** | **Join encrypted private channels** |
| ![North-up radar with fictional positioned nodes](screenshots/map.png) | ![Private channel form with channel name and shared-key input](screenshots/join.png) |
| **Saved repeaters first** | **Remote repeater settings** |
| ![Nodes list with a saved repeater at the top](screenshots/nodes.png) | ![Repeater settings menu with name, owner info, advert interval and path hash size](screenshots/repeater-settings.png) |

### Web client

Manage conversations, choose emojis, and adjust radio settings from a paired
desktop or phone browser. The Linux app uses the same interface in its desktop window. Screenshots below use fictional data.

| Chat with searchable emoji | Radio and device settings |
| :---: | :---: |
| ![Web chat with the common emoji picker](screenshots/web-chat.jpg) | ![Web settings for presets, coding rate, scope and path hashes](screenshots/web-settings.jpg) |

<p align="center"><img src="screenshots/web-mobile.jpg" width="280" alt="Mobile web client with compact toolbar and emoji picker"></p>

**Traffic** shows a live, filterable stream of all valid MeshCore packets received by the radio, including encrypted traffic for other nodes. Use colored type filters and see node names, readable joined-channel messages and your incoming DMs, advert summaries, compact D/nR route markers and RSSI/SNR. Pause, search, clear or group duplicate receptions. Other encrypted packets remain labeled Encrypted. The latest 500 receptions stay in memory only. Available in the paired web client and the Linux/uConsole desktop app.

[Set up browser access and pairing →](docs/user-guide.md#browser-client)

## Install

### From the Cardputer app store

1. Open **Store** on your Cardputer Zero.
2. Search for **MeshCore**, or enter share code **`MCZR`**.
3. Install it, then open **MeshCore** from APPLaunch.

[View the app-store listing →](https://cardputer.cc/#/apps/MCZR)

You’ll need a **Cardputer Zero**, either supported **SX1262 LoRa CAP** (current
Cap LoRa-1262 or legacy Cap LoRa868), a suitable antenna, and the
**Debian 13 / ARM64 image with Python 3.13 and APPLaunch**.

### From a GitHub release

SSH into **your Cardputer Zero**, then run:

```sh
mkdir -p "$HOME/.cache/meshcore-zero"
curl -fL https://github.com/unagisan69/meshcore-zero/releases/latest/download/meshcore-zero_arm64.deb \
  -o "$HOME/.cache/meshcore-zero/meshcore-zero.deb"
sudo apt install "$HOME/.cache/meshcore-zero/meshcore-zero.deb"
```

<details>
<summary>Prefer wget?</summary>

```sh
mkdir -p "$HOME/.cache/meshcore-zero"
wget -O "$HOME/.cache/meshcore-zero/meshcore-zero.deb" \
  https://github.com/unagisan69/meshcore-zero/releases/latest/download/meshcore-zero_arm64.deb
sudo apt install "$HOME/.cache/meshcore-zero/meshcore-zero.deb"
```

</details>

Open **MeshCore** from APPLaunch. Refresh or restart the launcher if its icon
hasn’t appeared. Updates preserve your identity, channels, and message history.

### Linux / uConsole AIO v2

Download the [Linux preview package](https://github.com/unagisan69/meshcore-zero/releases/tag/linux-v1.0.10-preview.4) on an **ARM64 Debian 13 / Python 3.13**
uConsole with the **HackerGadgets AIO v2 SX1262**. Install this Linux package
separately from the Cardputer package:

```sh
mkdir -p "$HOME/.cache/meshcore-zero-linux"
curl -fL https://github.com/unagisan69/meshcore-zero/releases/download/linux-v1.0.10-preview.4/meshcore-zero-linux_1.0.10%2Blinux4_arm64.deb \
  -o "$HOME/.cache/meshcore-zero-linux/meshcore-zero-linux.deb"
sudo apt install "$HOME/.cache/meshcore-zero-linux/meshcore-zero-linux.deb"
```

Open **MeshCore Zero Linux** from the applications menu. It opens maximized;
you can pin the app to your desktop panel. In **Settings → Web interface**, enable
network access and choose **Pair a browser** to use it from another device.

The preview supports channels, DMs, emojis, replies, repeater tools, map/GPSD,
regional/custom radio profiles and headless web operation. It uses its own data
directory and preserves other installed MeshCore clients. **The Cardputer-only
identity and full-backup screens are not yet included.** Closing the desktop
window also closes the preview's radio and web listeners; use
`meshcore-zero-linux --headless` for operation without a window.

[Linux hardware, GPS, web pairing and build instructions →](docs/linux.md)

## Getting started (Cardputer)

1. **Match your local mesh.** Choose **Settings → Radio & GPS → Region**, then restart to apply.
   Your radio settings must match the nodes you want to reach.
2. **Set your name** in **Settings → Identity & backups → Node name**.
3. **Join a conversation.** Open **Join** for a hashtag channel, a private channel
   with a shared key, or Public. Hashtag is the default type.
4. **Start chatting.** Select a conversation, type your message, and press
   **Enter**. For a DM, select a chat node in **Nodes → Open chat**.

The app sends one flood advert after its startup checks. Public uses a globe,
hashtag channels use **#**, private channels use a lock, and DMs use **@**.

## Controls

| Key | Action |
| --- | --- |
| **Tab** | Switch immediately between Chats, Join, Nodes, Map, and Settings |
| **F / X** or **Fn arrows** | Move up / down outside text fields |
| **Z / C** or **Fn arrows** | Move left / right outside text fields |
| **Enter** | Open, select, confirm, or send a typed message |
| **Backspace** on a channel in Chats | Open channel options |
| **/** in Nodes | Search node names or public keys |
| **Up**, then **Enter** in a channel | Select a message and open Reply / View route |
| **S** on a successful repeater status page | Open repeater settings |
| **Esc** | Short press: go back. Hold for **3 seconds** to exit to the launcher; release early to cancel the countdown |

**Exiting the app:** press and hold **Esc for 3 seconds**. A countdown and progress bar show how long to keep holding. **Release Esc early to cancel exiting**; the short press goes back instead. Tapping Esc in Chats keeps the app open. An active app update remains protected from interruption.

The device’s top row uses the same chat, plus, people, map and gear icons as the web toolbar, with the active page highlighted. Desktop web buttons show icons alongside their labels; mobile keeps the full-width icons-only toolbar.

Letters type normally in focused text fields. **Settings → Display & sound → Auto-dim** offers **30s** (default), **60s**, **300s**, or **Never**,
independent of system DarkTime. The first keypress after display sleep wakes the
screen without activating anything. Updates keep the display awake throughout checking, downloading, verification, and password entry; your normal auto-dim interval resumes afterward.

**Settings → Display & sound → Wake on message** is **On by default**. A new
incoming message in the currently open channel wakes a dimmed display for
**10 seconds**, then it dims again. Each new message in that channel restarts
the 10-second window. Pressing a key resumes your normal Auto-dim interval;
messages do not shorten the timeout while you are actively using the screen.
Other conversations, duplicate packets, and your own echoed messages leave it
asleep. Turn this setting **Off** to keep the display dark until a keypress.

**Background receiver** is available in **Settings → Background receiver**, and is **Off by default**. Enabling it requires confirmation: **disable it before using another app that uses the LoRa CAP**. When MeshCore closes, a non-root user service keeps receiving channels and DMs into the same history, including unread counts. Reopening MeshCore stops that receiver before the foreground app starts its radio. There is a brief reception pause during each handoff; radio delivery cannot be guaranteed.

The receiver does not use the screen, keyboard, web client, GPS broadcasting or message chimes. It starts on a normal app exit, not a forced kill, and does not start on boot: open MeshCore and close it to start the enabled receiver. Disable it in Settings before leaving MeshCore to use another LoRa app, or run `/usr/share/APPLaunch/bin/meshcore-zero --stop-background` over SSH. To check it, use `systemctl --user status meshcore-zero-receiver.service`. Backup restore leaves background reception Off until explicitly enabled again.

**Low power mode** is available in **Settings → Display & sound**. After a
confirmation warning, it disables Wi-Fi and pauses the web client while keeping
LoRa reception active. It also enables autosuspend for the internal USB Ethernet chip when present,
parks launcher audio, suppresses chimes, and reduces UI work while the display is dark.
USB permission may require your system password, used once and never saved.
Turn the mode off or exit MeshCore to restore the previous Wi-Fi state and
USB/audio state and normal app behavior. Wi-Fi that was already off stays off. This is a session-only
choice, off by default; it is not enabled automatically on the next launch.

[Full controls and everyday use →](docs/user-guide.md#everyday-use)

## Offline maps

In **Map**, choose **Street map** in the browser, or press **V** on the device
to switch between Street and Radar. Open **Offline maps** in the browser,
press **D** on the device map, or use **Settings → Radio & GPS → Offline maps**.
In the web client, pan to the area you want first. Choose a **1, 5, 10 or 25 km
radius** around the visible centre (the selected centre on the device) and
confirm the download. When it completes, the map switches to the new saved area
and resets its zoom. A rounded area boundary is sent to the selected Overpass provider; node names,
keys and messages are not sent. No account or API key is required. **Auto** chooses a regional Dresel server.
You can choose a region explicitly near coverage boundaries, or select the global
Private.coffee source. Exactly one provider is queried per download; availability
and map coverage depend on that provider.

The lightweight map includes roads, water, coastlines and place names where
available. One area is stored on the device at a time and survives app restarts.
Downloads have a 16 MiB limit and require 32 MiB free storage. Dense areas may
need a smaller radius. Progress, cancellation and removal are available; a
failed or cancelled download keeps the previous map. Allow at least a minute
between requests. Pan and zoom use the local extract without contacting a tile
server. Map extracts are separate from encrypted chat/identity backups and can
be downloaded again after restoring on another device.

**Saved area** in the web client, or **A** on the device, centres on the downloaded
area. **Use device GPS**, or **G** on the device, resumes location centring. **M** selects a manual centre on the device until
you choose GPS or the saved area again. These
controls do not change GPS broadcasting. A saved-area centre is labelled as a
map centre, not as your live location. Radar remains available without a map.

Node pins use the coordinates in the node’s saved advert. Position-report age
and advert-heard age are separate: hearing an old advert does not make its
location fresh. Old or unknown positions are hollow/muted. Reported coordinates
can be manually configured or inaccurate; remote positioning precision is not
reported by the advert. Nodes without valid coordinates are not plotted. The app
does not estimate locations from signal strength
or move overlapping pins. Use the node picker/arrow keys to select co-located
nodes. This is a simple mesh overview, not a navigation map.

Map data: [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright),
ODbL, retrieved through [Dresel regional Overpass](https://ovp.dresel.systems/) or
[Private.coffee global Overpass](https://overpass.private.coffee/)
([global provider privacy policy](https://overpass.private.coffee/#privacy-policy)).
The app does not bulk-download OpenStreetMap raster tiles.

## Node actions

Select a node in **Nodes** in the device app or web client to open its actions.
**Ping** requests a fresh route and shows round-trip time and the outgoing/return
paths. **Trace route** tests a learned relay route and shows per-hop SNR; run Ping
first if the path is unknown. Both actions transmit over LoRa. Some nodes may not
answer; a timeout does not prove the node is offline. For chat nodes, Trace tests
the relay route rather than the chat endpoint; use Ping for a direct chat node.
Three-byte learned paths use two-byte hashes for TRACE compatibility.

**Reset path** asks for confirmation, then clears only that node’s learned route;
it does not remove the contact or messages. **Share contact** shows a standard
MeshCore link/QR from the saved signed advert without transmitting. If no advert
is saved, it shows the public key instead. A shared advert can include the node’s
advertised location. The web client also lets you select the link/key to copy.

## Features

| Feature | What you can do |
| --- | --- |
| **Channels and DMs** | One inbox with message previews, unread counts, saved history, and offline color emoji |
| **Private channels** | Join with a shared Hex or Base64 key; channel keys stay masked on entry |
| **Channel options** | Mute notifications, set a scope override, clear history, or leave a channel |
| **Nodes and repeaters** | Search nodes, start DMs, prioritize saved passwords, request repeater status, edit supported settings, and open Ping / Trace route / Reset path / Share contact actions |
| **Map and GPS** | See advertised node positions on radar or a downloadable offline street map; share local GPSD or use direct GPS/UART or a manual centre; optionally broadcast fresh fixes |
| **Regional presets** | Automatically detect either supported CAP; choose community presets including Sacramento-Foothills, Scotland, Slovakia, Hungary, and experimental Japan, or create your own custom profiles |
| **Identity and backups** | Import/export firmware-compatible identities; create and restore password-encrypted full backups |
| **Browser client** | Searchable emoji picker; paired radio, GPS, name, display and sound settings and node announcements; compact chat with inline replies, observed hops and sender-to-DM navigation; public-key contact entry, node type sorting/filtering, encrypted repeater password saving, mobile toolbar icons, channel dialogs, repeater tools, signal charts and a wide desktop map with device GPS centering; off by default |
| **Everyday convenience** | Battery icon or percentage, message chimes, adjustable auto-dim, startup update checks, and in-app update progress |

### Settings at a glance

| Menu | Includes |
| --- | --- |
| **Donate** | Optional Bitcoin donation QR and full address |
| **Display & sound** | Auto-dim, wake on message (default On, 10-second wake), low power mode, battery icon/percentage, message sound |
| **Radio & GPS** | Region, coding rate, scope/path hashes, GPS broadcasting, announcement |
| **Identity & backups** | Node name, identity import/export, encrypted backup/restore |
| **Web interface** | Optional browser access and pairing |
| **Update app** | Check, download and install a GitHub release |

### Find the details

- [Private channels](docs/user-guide.md#private-channels) and [message confirmation dots](docs/user-guide.md#message-indicators)
- [Radio presets, scopes, path hashes, and airtime](docs/user-guide.md#radio-settings-and-caps) · [CAP compatibility details](docs/radio.md)
- [Map controls and GPS broadcasting](docs/user-guide.md#map-and-gps) — broadcasting is off by default
- [Browser access and pairing](docs/user-guide.md#browser-client) — Wi-Fi mode uses plain HTTP; use a trusted network or an SSH tunnel
- [Identity transfer](docs/user-guide.md#identity-import-and-export) · [Encrypted backup and restore](docs/user-guide.md#encrypted-backup-and-restore) · [Your data](docs/user-guide.md#your-data)
- [Updating and update logs](docs/user-guide.md#updating-and-update-logs)

In channel history, new messages return the view to the bottom. Scroll down to
the newest message to resume following incoming messages. [Message actions and route details →](docs/user-guide.md#message-actions-and-routes)

A green message dot means a matching radio echo or DM acknowledgement returned.
A muted grey dot means no confirmation has returned; it does **not** necessarily
mean the message failed. Channel echoes do not confirm delivery to every member.

## Support the project

If MeshCore Zero is useful to you, optional Bitcoin donations help support its development.
Open **Settings → Donate** on the Cardputer, or scan this QR with your Bitcoin wallet.

<p align="center">
  <img src="docs/images/donate-bitcoin.png" alt="Bitcoin donation QR code" width="185">
</p>

**Bitcoin · mainnet**

```text
bc1qfza9fgyrp7pe8kule4g690mhz7gavat8chqdu5
```

Donating is optional; all app features remain available without a donation.

## Help

**App freezes or can’t use the CAP?** Exit other radio apps first. Recent MeshZero
versions disable background operation by default; you do **not** normally need
to uninstall MeshZero. If its service still triggers MeshCore’s warning, follow
[the radio-conflict troubleshooting guide](docs/user-guide.md#troubleshooting-radio-conflicts).

For a bug report, include your **app version, OS image, CAP model/revision,
steps to reproduce, and relevant error logs**. Never post your identity database,
private keys, passwords, or unredacted backups.

[Report an issue](https://github.com/unagisan69/meshcore-zero/issues) ·
[Read the changelog](CHANGELOG.md) ·
[Browse releases](https://github.com/unagisan69/meshcore-zero/releases)

The app focuses on text messaging. Attachments, room-server login, and a custom
frequency editor are not currently included.

---

Independent client using [openHop Core](https://github.com/openhop-dev/openhop_core)
and the [MeshCore protocol](https://github.com/meshcore-dev/meshcore).
[MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
