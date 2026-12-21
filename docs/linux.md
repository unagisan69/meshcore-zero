# Linux / uConsole preview

This port runs the MeshCore engine directly on the HackerGadgets uConsole AIO v2 SX1262. A separate desktop window uses the same responsive interface as the web client. The first package targets ARM64 Debian 13 / Python 3.13, including uConsole CM4 systems running a Wayland desktop.

## Desktop and web access

Launch **MeshCore Zero Linux** from the desktop applications menu, or run `meshcore-zero-linux`. The window opens maximized. It can also be pinned to the desktop panel launcher. The window supports channels, DMs, replies, nodes, repeater tools, signal statistics, map and radio/custom-profile settings. Normal keyboard text entry and mouse/trackball interaction work through the desktop window.

In the window's **Settings → Web interface**, **Network access** enables or disables the network listener. Network access requires browser pairing. Choose **Pair a browser**, open the displayed device URL (default port 8470) on a trusted local network, and enter the temporary code. Browser sessions use the same database as the desktop. The desktop's private loopback listener does not require pairing, and pairing controls are never served to network browsers. HTTP is not encrypted; use a trusted LAN or SSH tunnel.

Closing the desktop window stops this preview's radio and web listeners. For operation without a window, run:

```sh
meshcore-zero-linux --headless
```

Stop it with Ctrl+C or SIGTERM. No background service is installed or enabled by this preview. System display idle/dimming and power management remain under Linux control. It does not access the Cardputer framebuffer, evdev keyboard, low-power helper, app updater or APPLaunch.

This preview implements the shared web-client feature set. The Cardputer-only identity interchange and full backup UI have not yet been added to the Linux window. Do not use the Cardputer's in-app updater/package on this Linux installation.

## Install / build

Download the [Linux preview release](https://github.com/unagisan69/meshcore-zero/releases/tag/linux-v1.0.10-preview.4). It is a separate
**meshcore-zero-linux** package, not the Cardputer .deb. Install on the uConsole:

```sh
mkdir -p "$HOME/.cache/meshcore-zero-linux"
curl -fL https://github.com/unagisan69/meshcore-zero/releases/download/linux-v1.0.10-preview.4/meshcore-zero-linux_1.0.10%2Blinux4_arm64.deb \
  -o "$HOME/.cache/meshcore-zero-linux/meshcore-zero-linux.deb"
sudo apt install "$HOME/.cache/meshcore-zero-linux/meshcore-zero-linux.deb"
```

### Building from source

Build on the target ARM64 Debian 13 system:

```sh
sudo apt install python3-venv python3-pil python3-numpy python3-spidev chromium psmisc raspi-utils pipewire-bin
python3 -m venv --system-site-packages .venv-linux
.venv-linux/bin/python scripts/package_linux.py
sudo apt install ./dist/meshcore-zero-linux_*_arm64.deb
```

The build downloads the frozen radio dependencies into its own `build/linux-runtime` directory. Packages and build files should live on persistent storage. The app runs as the desktop user, who needs access to SPI and GPIO (`spi` and `gpio` groups on Raspberry Pi systems). The app never invokes sudo itself.

For a source checkout, use:

```sh
.venv-linux/bin/pip install -r requirements.txt
.venv-linux/bin/python -m meshcore_zero --desktop --hardware aio-v2
```

The Linux package is named `meshcore-zero-linux`, separately from the Cardputer package and other uConsole MeshCore clients. Its data is stored in `$XDG_DATA_HOME/meshcore-zero-linux` (normally `~/.local/share/meshcore-zero-linux`) and includes its own identity, settings and messages. Existing clients and identities are not imported or overwritten.

## AIO v2 hardware

The profile explicitly selects SPI1 CE0, reset GPIO25, busy GPIO24 and IRQ GPIO26. GPIO16 powers the LoRa rail; the app holds it while running and restores its previous direction/level on clean exit. SDR, GPS and internal USB power rails are not changed. Other radio clients must be closed first: the app refuses an already-open SPI device and relies on exclusive GPIO ownership. It never stops another service.

References: [HackerGadgets setup and SPI/control wiring](https://hackergadgets.com/pages/hackergadgets-uconsole-rtl-sdr-lora-gps-rtc-usb-hub-all-in-one-extension-board-setup-guide), [vendor power-rail map](https://github.com/hackergadgets/aiov2_ctl), and [openHop AIO v2 profile](https://github.com/openhop-dev/openhop_repeater/blob/main/radio-settings.json). TCXO is driven from DIO3 at 1.8 V; DIO2 controls the RF switch. Other Linux radio boards are not yet supported by the desktop launcher.

The preview does not automatically announce on startup. **Announce this node** remains an explicit action. GPS broadcasting defaults to Off; enabling it in Settings requires confirmation before location can be transmitted. GPS centring can use an already-running local GPSD instance; this preview does not enable the GPS rail or change its service. Radio/message/region rules are shared with the Cardputer app.
