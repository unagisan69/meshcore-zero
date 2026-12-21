# Changelog

## 1.0.11 — Unreleased

- Refine Traffic into a compact colored console with type chips, node/content search, day separators, D/nR routes and RSSI/SNR. Correlate normal accepted channel/DM/advert events with received packets, without storing raw encrypted payloads. Add optional deduplication and incremental updates for decoded details and repeated receptions. Pass 318 regressions including delayed-content, duplicate, pause, clear and safe-text browser fixtures; verify an actual #testing reception with sender/content and an unrelated encrypted reception in the installed Cardputer web console.

- Add Traffic to the web client and Linux/uConsole desktop frontend: live received packet types, routing, hop counts, relay hashes, size, RSSI and SNR. Include pause/resume, type and text filters, and local clear. Retain at most 500 receptions in memory, poll incrementally, and keep encrypted payloads and credentials out of the feed.
- Build and install the matching Cardputer package so its paired web client also serves Traffic; preserve a private on-device database backup and align the package manifest at 1.0.11. Reopen the installed package remotely and verify Traffic in Chrome against the Cardputer web server; settings, channels and messages compare unchanged to the pre-install backup. Physical LCD confirmation remains unavailable while the device is out of reach.
- Pass 315 regression tests, build/install the Linux package through its desktop entry, inspect actual maximized uConsole rendering, and verify live reception from a separate device on #testing plus pause/resume and filters in Chrome.

## 1.0.10 — 2026-12-21

- Publish GitHub v1.0.10, Linux/uConsole preview 4 and the Cardputer app-store update (submission #1841). Verify both live store registries list 1.0.10 with the tested package checksum, and verify the in-app updater finds the new GitHub release. Refresh public download links and store feature descriptions.

- Fix downloading after panning: use the visible viewport centre instead of the old GPS/manual/map origin. Automatically centre and zoom to a newly saved area in both interfaces, and ignore out-of-order web map responses.

- Add one replaceable offline street-map area to the device and web client: roads, water, coastlines and place names from bounded OpenStreetMap / Overpass extracts. Choose 1/5/10/25 km radius, see download progress, cancel or remove a map, and retain the last good map on failure. Store maps privately on persistent storage, with bounded downloads, confirmation and attribution.
- Keep Radar and add a Street map view; provide explicit saved-area centring without changing the user’s GPS/manual location or broadcasting policy. Map browsing needs no external tile service.
- Project basemap features and node pins consistently. Decode coordinates and report age from the same saved advert; retain separate advert-heard age, mark unknown/old reports, and avoid invented RSSI-based locations or overlapping-pin offsets. Add a positioned-node selector to the web map.
- Pass 314 regressions and ten focused ARM64 tests (the browser geometry test runs locally/in CI). Build both packages, verify an actual regional download and local map reuse, inspect the installed Chrome street map and native 320×170 render, and preserve existing device data and GPS policy. Cached native map redraws measured about 9 ms after the first render. Cardputer physical LCD verification remains pending.

## 1.0.9 — 2026-12-21

- Publish GitHub v1.0.9 and the separate Linux/uConsole preview 3; update Linux download links while retaining the separate stable Cardputer update channel.

- Add a node actions menu to the device and web client, retaining Open chat and Request status alongside Ping, Trace route, Reset path, and Share contact.
- Ping refreshes a learned route and reports round-trip time and outgoing/return paths. Trace shows round-trip relay hashes and SNR, including compatible two-byte traces of three-byte learned paths. Match replies to the active request and remove listeners on timeout or shutdown.
- Confirm local path resets. Share saved signed adverts using standard MeshCore links and QR codes, with a public-key fallback when no advert is available. Protect web sharing behind browser pairing.
- Include QR generation in the offline runtime and invalidate dependency caches when the runtime lock changes. Remove private build paths from bundled Python helper launchers.
- Pass 302 regressions plus eight focused ARM64 tests, including independent QR decoding and delayed web-result handling. Verify the installed Linux web menu and contact QR in Chrome. Build both package variants; Cardputer physical LCD and live Ping/Trace radio validation remain pending.

## Linux preview 2 — First public Linux/uConsole release

- Publish `linux-v1.0.8-preview.2` as a separate GitHub prerelease with the ARM64 Linux package and SHA256SUMS. Verify its 68 application files match the tested uConsole installation, scan the package for private build details, and confirm the stable release remains v1.0.8.
- Announce Linux/uConsole support in the README, publish a separate Linux preview download and installation guide, and retain the stable Cardputer update channel. Remove build-machine paths from the bundled helper shebang.
- Open the Linux desktop window maximized and give it a stable window class for launcher integration. Verify the packaged desktop launcher and maximized rendering on the uConsole.
- Verify GPSD receiver communication; the live receiver had no visible satellites or position fix during this check, so location-advert delivery remains unverified.

## Linux preview 1 — Unreleased

- Add a separate Linux desktop host using the shared responsive web interface and a dedicated data directory. Keep paired LAN browser access available alongside the local app window.
- Add an explicit uConsole AIO v2 SPI/GPIO profile and LoRa-rail ownership/restoration. Refuse an occupied SPI bus and keep other clients, identities and services intact.
- Add a separate Debian 13 ARM64 package and desktop menu entry. Keep Cardputer-specific display, keyboard, power and update code out of the desktop lifecycle.
- Document preview scope, build/install steps and board sources in docs/linux.md.
- Pass 292 local regressions and six Linux-host tests on the target ARM64 system. Verify packaged desktop-menu startup, visible window rendering, live mesh reception, paired network access and blocked unauthenticated access. Verify window exit releases SPI, restores the prior LoRa-rail state and stops listeners.

## 1.0.8 — 2026-12-10

- Publish the stable GitHub release and Cardputer app-store update (submission #1496); verify both live registries list 1.0.8 with the tested package checksum.
- Review and integrate PRs #15 and #16 together; pass all 286 combined regressions, including web draft preservation and effective override copying. Pass the focused ARM feature tests (browser DOM regression runs locally and in CI). Verify the installed custom-profile editor through APPLaunch and physical LCD transfers without saving a new profile or changing the active radio; verify authenticated foreground/background web access.

- Add custom radio profiles. In the Region picker, **N** creates a profile from the highlighted preset and **E** edits or deletes one. The web Settings page has matching New/Edit/Delete custom profile controls. Custom profiles appear first, are stored locally in their own namespace, and survive preset refreshes and app updates. Encrypted backups include them.
- Apply the same band rules to custom profiles as to presets: 868–923 MHz works normally, up to 928 MHz needs the Cancel-first experimental confirmation, and other bands are refused. TX power follows the conservative band defaults. Saving never selects or retunes the radio, and the profile in use cannot be deleted.
- New profiles on both the device and the web start from the source preset's effective coding rate and path size, including saved overrides.
- Saving, cancelling or deleting a custom profile on the web Settings page keeps unsaved changes elsewhere on the form.
- Fill the web coding-rate control from the selected preset’s saved override rather than its base value.
- Add regression tests for custom-profile validation, refresh survival, editing, deletion, backup/restore, the device editor, override copying, the web API and web draft preservation (282 tests in total).
- Contributor reports field-testing custom profiles on a Cardputer Zero on the Sacramento-Foothills mesh. A profile created on the device from the Foothills preset was selected and started the radio (the status shows its name). It received mesh packets indoors with 0% damaged, a median 1.2 dB above noise, at −103 dBm, and reached a node in Visalia over 9 hops.
- Add **Announce this node** to the web client’s Settings page, using the same flood-advert path as the device’s Radio & GPS action. Ask before announcing while GPS broadcasting is on, and require an unsaved node name to be saved first.
- Refuse web announcements until the radio has finished startup checks, while radio settings are being applied, while another transmission or announcement is in progress, and when the regional airtime budget is exhausted. Report other failures without exposing device details.
- Add web API regression tests for success, readiness, busy and concurrent requests, and failure reporting (275 tests in total).

## 1.0.7 — 2026-12-10

- Publish the stable GitHub release and Cardputer app-store update (submission #1494); verify both live store registries list 1.0.7 with the tested package checksum.
- Prevent APPLaunch’s parallel Esc watchdog from killing foreground shutdown before the receiver resumes; keep exclusive keyboard ownership until the handoff is queued. Start the foreground web listener only after the receiver releases its port.
- Keep the configured web client available while the optional background receiver runs, retaining paired-browser access, messaging, settings, repeater management and local GPS map centring. Release the web listener and radio before foreground handoff; keep automatic GPS adverts, chimes and display ownership off in the background.

- Pass 271 local tests and 28 focused ARM regressions. Verify packaged APPLaunch startup, physical LCD transfers, authenticated web access in both modes and automatic receiver/web resumption after holding Esc. The full ARM run exposed an unrelated Japan energy-sensing timing assertion; all other tests pass with the test dependencies loaded.

## 1.0.6 — 2026-12-10

- Publish the stable GitHub release and Cardputer app-store update (submission #1490); verify both live registries list 1.0.6 with the tested package checksum.
- Add the Sacramento-Foothills preset from @Kayyluhh’s PR #15: 909.875 MHz, BW62.5, SF9, CR4/5, 20 dBm, unscoped and 1-byte paths. Document regional sources and preserve existing regional overrides. The custom-profile editor portion remains under review.
- Pass 268 local and ARM tests. Verify the packaged preset row through APPLaunch with physical LCD transfers, without selecting it or changing the active radio profile.

## 1.0.5 — 2026-12-10

- Publish the corrected stable GitHub release and Cardputer app-store update (submission #1480); verify both live registries list 1.0.5 with the tested package checksum. Close the superseded 1.0.4 submission.

- Keep the optional non-root receiver unit in the app’s private directory and register it with the user service manager when enabled, meeting the app-store install-path policy. Refresh that link after upgrades and stop an already-running receiver even if its old unit file was removed.
- Queue background startup without holding the foreground app open during radio initialization, allow slower first-time registration, and report failed worker startup on the next foreground handoff.
- Supersede the rejected 1.0.4 store submission; preserve the existing 1.0.4 GitHub package.
- Pass 267 local and ARM tests and the official store install-path validator. Verify packaged APPLaunch startup safely stops the running receiver after removal of its old unit file.

## 1.0.4 — 2026-12-10

- Add an optional non-root background receiver, Off by default, with an explicit LoRa-conflict warning before enabling. Keep receiving into existing channel/DM history while the foreground app is closed; stop the service before foreground radio startup. Brief radio pauses occur during handoff.
- Keep the background receiver free of screen/keyboard ownership, web listeners, chimes, GPS broadcasting and extra startup adverts. Add Settings and CLI controls; restore backups with background reception Off.
- Pass 264 local regressions and ARM service/backup checks. Verify packaged APPLaunch startup, the warning, user-service radio ownership, operation alongside system Settings, clean foreground handoff and CLI disabling. Test message/unread persistence with isolated fixtures; retain device identity and original history.

## 1.0.3 — 2026-12-09

- Clarify the README exit instructions: hold Esc for three seconds, release early to cancel exiting, and use a short press to go back (documentation updated 2026-12-10).

- Publish the stable GitHub release and Cardputer app-store update (submission #1464); verify both live registries list 1.0.3 with the tested package checksum.

- Require a continuous three-second Esc hold to exit, with a countdown and progress bar. Short presses go back without closing the app; releasing early cancels the exit. Ignore hardware key repeats and retain update installation protection.
- Pass 257 local and ARM regression tests. Install through APPLaunch; verify physical LCD countdown transfers, short-press/early-release cancellation and full-hold exit while preserving identity, channels and original messages.

## 1.0.2 — 2026-12-07

- Publish the stable GitHub release and Cardputer app-store update (submission #1414); verify both live store registries list 1.0.2 with the tested package checksum.

- Keep the display awake throughout update checks, downloads, verification, password entry and installation, then resume the configured auto-dim interval.
- Match the native app’s dark palette and accent colors to the web client, and replace the five native tab labels with matching centered icons.
- Show icons beside desktop web toolbar labels while retaining the compact icons-only mobile toolbar.
- Pass 251 local and ARM regression tests. Verify the installed update display stays lit beyond a 30-second timeout, resumes normal dimming afterward, and refreshes the physical LCD through mapped writes. Refresh native and desktop web screenshots.

## 1.0.1 — 2026-12-07

- Publish the stable GitHub release and Cardputer app-store update (submission #1408); verify both live store registries list 1.0.1 with the tested package checksum.

- Make the mobile web header icons-only and distribute its buttons evenly across the full width, with 44-pixel-high tap targets. Keep desktop branding and accessible button labels.

## 1.0.0 — 2026-12-07

- Publish the stable v1.0.0 GitHub release and Cardputer app-store update (submission #1406). Verify both live store registries list 1.0.0 with the tested package checksum.

- Release MeshCore Zero 1.0 with the complete standalone client and optional paired web client. Include the searchable emoji picker, shared radio/device settings, compact mobile toolbar and corrected Settings gear from the 0.1.45–0.1.46 builds.
- Publish full-resolution desktop/mobile web screenshots in the README, and expand the app-store gallery to six native screenshots.
- Keep web radio apply unavailable until the radio has completed device startup checks.
- Pass 250 local and ARM64 regression tests and GitHub CI. Install/open the final package through APPLaunch; verify paired web settings, live radio apply and physical LCD transfers while preserving identity, channels, history and the base device’s existing 2-byte paths.

## 0.1.46 — 2026-12-07

- Replace the uneven web Settings symbol with a symmetric eight-tooth gear, keeping the same compact toolbar size and accessible label.

## 0.1.45 — 2026-12-07

- Add a searchable emoji picker beside the web message input, with common reactions and radio, travel, weather and outdoor symbols. Insert at the cursor and keep UTF-8 message limits accurate. Emoji use the browser’s native font.
- Add a paired web Settings page for node name, region presets, coding rate, scope, 1/2/3-byte paths, GPS broadcasting, auto-dim, wake-on-message, battery display and sound. Save radio changes first, then explicitly apply them without closing the web client. Retain GPS/experimental-preset confirmations and CAP restrictions.
- Add desktop and mobile web screenshots with fictional data to the README; use the designated base device exclusively for development/testing.
- Pass 249 local and ARM64 tests and GitHub CI. Verify emoji cursor insertion, search and byte limits in desktop/mobile layouts. Install/open through APPLaunch, confirm the paired settings API and live radio apply, verify LCD transfers, and preserve identity, channels, history and existing 2-byte paths.

## 0.1.44 — 2026-12-07

- Publish to GitHub and the Cardputer app store (submission #1384); verify both deployed registries list v0.1.44 with the tested package checksum.

- Add optional encrypted repeater password saving and confirmed forgetting in the browser client; save only after a successful status request and share saved passwords with the device UI.
- Add browser node sorting by type/name/last heard and filtering by node type, with saved repeaters first.
- Use accessible icon buttons for the compact mobile toolbar, retaining desktop text labels.
- Add public-key contact entry from browser Nodes and sender dialogs; include existing DM contacts when matching channel senders and restore missing radio contacts from known DM keys without replacing learned routes.
- Pass 244 local and ARM64 tests, build/install through APPLaunch, verify physical LCD SPI transfers, and preserve device identity, conversations and history.
- Document DM key exchange requirements and unconfirmed-delivery limitations; verify a real DM acknowledgement and bot reply after correcting the recipient radio’s full contact table.

## 0.1.43 — 2026-12-06

- Publish to GitHub and the Cardputer app store (submission #1383), including the v0.1.42 web improvements; verify both live registries list v0.1.43 with the tested package checksum.

- Pass 241 local and ARM64 tests. Verify paired desktop/phone layouts, sender-to-DM navigation, separate draft retention and simulated private replies in the browser. Install/open through APPLaunch; verify physical LCD transfers, hostname-served asset integrity and sender-action pairing protection. Preserve identity, channels and history; no private-message radio tests are transmitted.

- Widen the desktop web map with an undistorted landscape view, retaining square phone layout and matching pan/zoom coordinates.
- Group Add Channel with the right-hand navigation tabs. Remove the Node: prefix and render radio status as plain text after the node name, separated by a dash. Move sender/timestamp/hops above message text.
- Add clickable incoming sender names for private messages: use known keys for existing DMs, exact unique discovered chat-node matches for channel senders, and a public-key picker or Nodes search for ambiguous/unknown names. Never guess from partial names or send merely by opening a DM.
- Verify incoming DMs appear in browser history and web sends use the encrypted direct-message backend with acknowledgement tracking.

## 0.1.42 — 2026-12-06

- Pass 238 local and ARM64 tests. Verify desktop/phone layouts, inline replies and all join dialog types with disposable browser data. Install/open through APPLaunch; verify physical LCD transfers, hostname-served asset integrity and pairing enforcement for new channel/GPS actions. Preserve real identity, channels and history; no real channel mutations or location broadcasts are used for testing.

- Redesign the browser client with a centered MeshCore Zero toolbar, Channels/Nodes/Signal/Map navigation, Add Channel and sign-out controls, responsive conversation panels and compact chat bubbles inspired by the supplied reference.
- Replace Reply text buttons with accessible inline arrow icons. Separate brighter sender names from muted dates/times and display observed hop counts, retaining unknown routes as — hops and identifying outgoing counts as echoes rather than delivery.
- Add a default-Hashtag Add Channel dialog with Private Hex/Base64 shared-key and Public options, plus confirmed Leave channel matching native history deletion and radio-busy protection. Clear secret inputs and synchronize native views after leaving.
- Add local-only device GPS centering to the web map with a short expiring read lease, fresh-fix waiting state and manual-position fallback; do not enable location broadcasting or use browser geolocation.

## 0.1.41 — 2026-12-06

- Publish to GitHub and the Cardputer app store (submission #1381); verify both live registries list v0.1.41 with the tested package checksum.

- Pass 233 local and ARM64 tests. Install/open through APPLaunch; verify physical LCD transfers and actual Settings enable/disable with Wi-Fi and web restoration. Verify real PipeWire stream parking and exact routing restoration, including after a killed parent. Run the installed USB helper; no matching chip is present on the test device, so chip-specific autosuspend/restoration is verified with simulated sysfs devices. Preserve identity, conversations and history.

- Add session-only Low power mode under Display & sound, with Cancel selected on the Wi-Fi/SSH/web/update warning. Keep LoRa reception, message wake, GPS and saved data active; suppress chimes without changing the saved preference.
- Snapshot and durably journal Wi-Fi state before disabling it. Restore only Wi-Fi changed by the mode on disable/exit; a short-lived unprivileged pipe guardian also restores after app crashes. Retry interrupted recovery at next launch; do not install a background service or store credentials.
- Apply targeted internal USB Ethernet autosuspend (`0fe6:9900`) with a transient, fixed-operation privileged helper and optional system-password prompt; restore prior policy on exit/crash. Park only launcher audio on a private silent sink and restore its original routing. Credit cz-battery-saver’s MIT implementation approach.
- Pause the web interface without altering its saved preferences, restore it on mode disable, and reject app updates until low power mode is off. Skip dark-screen rendering and reduce UI polling without slowing radio reception or event-driven keyboard wake.

## 0.1.40 — 2026-12-06

- Publish to GitHub and the Cardputer app store (submission #1378); verify both live registries list v0.1.40 with the tested package checksum.

- Pass 226 local and ARM64 tests; verify reply draft preservation, simulated repeater status/telemetry and confirmed edits in the browser, including a phone-width layout. Install/open through APPLaunch; verify hostname HTTP access, favicon integrity, pairing enforcement and host filtering on the real device. Preserve identity, conversations and history.

- Allow the device’s own hostname and .local name for the paired Wi-Fi browser client while preserving host allowlisting, pairing and same-origin protections. Show the hostname URL on the device.
- Add web message Reply buttons that prepare display-name-only drafts without quoting or sending; preserve existing drafts and radio byte limits.
- Add asynchronous repeater status, decoded stats/telemetry and allowlisted settings read/edit from web Nodes, with password or locally saved password authentication and explicit change confirmation. Never return credentials or raw protocol bytes.
- Use the MeshCore Zero app icon as the web favicon.

## 0.1.39 — 2026-12-06

- Clarify the README setting path, default-on behavior, 10-second message wake window, extension on each new message and return to normal Auto-dim on keypress.

- Publish to GitHub and the Cardputer app store (submission #1370); verify both live registries list v0.1.39 with the tested package checksum.

- Pass 221 local and ARM64 tests, including repeated-message extensions and keypress recovery of the normal timer.
- Limit message-triggered display wake to 10 seconds, extended by each new message in the open channel. A keypress resumes normal Auto-dim; messages do not shorten an actively used screen’s timeout.

## 0.1.38 — 2026-12-06

- Pass 219 local/ARM64 tests. Verify the installed receive hook against the real backlight using disposable events: the current channel wakes it, while another channel, duplicates and the disabled preference do not. No radio is opened for this check; preserve real identity, conversations and history.

- Add Settings → Display & sound → Wake on message, enabled by default. Newly accepted incoming messages wake the screen only while that channel is open, restore the normal brightness and restart the Auto-dim timer. Preserve the setting in encrypted backups.
- Keep wake behavior independent of message sound/channel mute, since the channel is actively open; ignore duplicate packets, outgoing echoes, DMs, other channels and hidden channel views. Wake does not type, send, or discard drafts.

## 0.1.37 — 2026-12-06

- Publish v0.1.37 to GitHub and the Cardputer app store (submission #1357); verify the tested package checksum in both live store registries.

- Pass 213 local/ARM64 tests and GitHub CI; install/open through APPLaunch. Verify native LCD transfer activity and independently decode the actual donation framebuffer to the supplied address. Preserve identity, joined conversations and original history; publish the README donation section and funding link.

- Group Settings into Display & sound, Radio & GPS, Identity & backups, Web interface, and Update app, with Donate first. Use stable action IDs so subpages return to their original group/item.
- Add an offline Bitcoin donation screen with the full supplied public address and a plain high-contrast QR. Decode and checksum-validate the wallet screenshot destination, independently decode both generated QR assets and the composed app screen, and add public donation information to the README. No wallet screenshot, private keys, balances or payment processing are included.

## 0.1.36 — 2026-12-05

- Publish v0.1.36 to GitHub and the Cardputer app store (submission #1354). Verify both live store registries list the tested package with matching SHA-256; keep the in-app updater release assets aligned.

- Pass 209 local/ARM64 tests and GitHub CI; install/open through APPLaunch. Verify Never stays lit beyond 30s, 30s blanks the physical backlight, and the wake Enter is consumed without cycling the setting. Preserve private app data and verify the system configuration remains unchanged.

- Change Reply to insert only `@Display name: `, preserving existing draft text and omitting the original message body. Keep radio byte-limit validation and explicit Enter-to-send.

- Add Settings → Auto-dim: 30s, 60s, 300s, Never; default to 30s. Apply changes immediately and persist them in local settings and encrypted backups.
- Use this app-local timeout while MeshCore is open, leave system DarkTime unchanged, and keep wake-key consumption, active radio reception while dark, and brightness restoration on exit.

## 0.1.35 — 2026-12-05

- Pass 206 local and ARM64 tests, install/open through APPLaunch, verify physical Nodes search and percentage display, and exercise real #testing reply transmission and captured echo-route viewing. Preserve identity, joined conversations and original message history.

- Add / search on Nodes for case-insensitive names and public keys, with literal text entry and saved-password priority preserved.
- Add highlighted channel-message selection with Up/Down and Enter → Reply / View route. Replies create editable, size-checked plain-text quotes without sending automatically or discarding drafts. New messages and scrolling down to the newest message restore bottom-follow; open action menus keep a stable target.
- Capture the first observed incoming or echoed channel path with 1/2/3-byte hop hashes and last-leg signal measurements. Show unknown/ambiguous hash matches honestly; old messages and direct packets explicitly report unavailable route details. Include route metadata in encrypted backups while accepting older backups.
- Add Settings → Battery display: Icon / Percentage. Keep Icon as the default and use only the existing fuel-gauge reading.

## 0.1.34 — 2026-12-04

- Publish v0.1.34 to GitHub and the Cardputer app store (submission #1303); verify matching package checksums in both live store registries. Reply to issue #12 and keep it open for the reporter’s confirmation.

- Verify 199 local/ARM64 tests, GitHub ARM64 packaging, APPLaunch startup, physical LCD refresh and keyboard response. Receive a fresh fix and satellite reports through a real local GPSD daemon; preserve identity, conversations and history, with location sharing kept off.

- Fix issue #12: use an existing local GPSD daemon instead of rejecting an active gpsd.socket. Discover the CAP receiver, share its read-only TPV/SKY stream, reconnect after disconnects, and retain direct UART fallback without stopping services.
- If GPSD explicitly has no CAP receiver configured, allow UART fallback only after console/service and port-owner checks. Bound stream buffers, ignore other receivers, reject stale/invalid cached fixes, and preserve opt-in location broadcasting.

## 0.1.33 — 2026-12-02

- Refresh README screenshots from the current UI with fictional data, add a six-screen gallery and quick navigation, and move detailed instructions into a linked user guide. Correct outdated GPS and release-specific wording.

- Prioritize nodes with saved repeater passwords in the Nodes list.
- Add S → Settings from a successful repeater status page: read/edit name, owner info, flood advert interval and path hash size through the authenticated remote CLI. Require explicit Apply confirmation and a successful repeater reply; report denied, unsupported and unanswered commands without claiming success.

- Add an optional browser client (Settings > Web interface) for conversations, sending, joining hashtag channels and browsing nodes. Off by default. It serves this device only, for use through an SSH tunnel, unless Wi-Fi access is allowed; Wi-Fi access pairs each browser with a one-time code shown on the device.
- Browser client: add a Signal view with live reception, traffic, damaged packets and named-spot comparison, held in memory only.
- Browser client: add an offline Map of nodes that share a location.

## 0.1.32 — 2026-11-24

- Publish to GitHub and the app store (submission #779); verify both live registry versions/checksums. Pass 148 local/ARM64 tests and GitHub CI; verify Settings and Join navigation/text focus through APPLaunch with physical LCD transfers, preserve private device data, and answer/close issue #9.

- Extend launcher-style F=Up, X=Down, Z=Left and C=Right across non-text controls, including menus, region/node lists, map controls and confirmations (issue #9).
- Apply aliases by focused control and modal state; preserve letter entry in message composers, channel names/keys, scopes, passwords, identity inputs and file paths. Keep Fn arrows available.
- Document selector-versus-text-field behavior in the README.

## 0.1.31 — 2026-11-24

- Publish to GitHub and the app store (submission #778); verify both live registry versions/checksums. Pass 143 local/ARM64 tests and GitHub CI; open the packaged warning through APPLaunch, verify physical LCD transfers and the default-Cancel action, and preserve the real device’s US profile, identity, channels and history without a 927 MHz RF test.

- Allow nearby upper-900 MHz presets such as SoCal 927.875 MHz after an Experimental frequency warning with Cancel selected. Keep 433 MHz/distant bands blocked and bound the occupied band to 928 MHz.
- Remember acceptance per preset/RF parameter set, require fresh confirmation after changed RF defaults, and preserve/validate it in encrypted backups. Selecting a preset still requires restarting to apply.
- Label experimental rows and document that out-of-rating CAP operation and RF performance remain unverified.

## 0.1.30 — 2026-11-23

- Publish to GitHub and the app store (submission #766); verify both live registry versions/checksums. Pass 139 local/ARM64 tests and GitHub CI; verify F/X and arrow events through APPLaunch with physical LCD transfers and preserve identity, channels and history.

- Add F/X as Up/Down shortcuts in the Chats conversation list, alongside Fn+F/Fn+X arrow navigation. Keep literal F/X entry in messages and forms, and update the inbox hint and README controls.

## 0.1.29 — 2026-11-23

- Publish to GitHub and the app store (submission #750); verify both live registry versions/checksums. Pass 138 local/ARM64 tests and GitHub CI; confirm the installed picker through APPLaunch and the physical LCD, and verify a live 27-preset API cache without changing the saved US radio selection or private device data.

- Add the full MeshCore community preset API catalog, including Hungary (869.618 / SF7 / BW62.5 / CR4/5 / 2-byte paths), with a bundled offline snapshot and validated persistent cache (issue #8).
- Refresh stale catalogs quietly at startup; add R to refresh immediately in Region. Bound fetches and clean up the child at exit; keep last-good presets offline.
- Pin selected radio/path defaults until explicit reselection, preserve legacy profiles and user overrides, and include downloaded profiles in encrypted backups. Mark presets outside the CAPs’ rated band unavailable.
- Apply airtime accounting by frequency band so newly downloaded European profiles retain physical TX guards.

## 0.1.28 — 2026-11-23

- Publish to GitHub and the Cardputer app store (submission #733); verify both live registry versions/checksums. Pass 130 local/ARM64 and GitHub CI tests, confirm the installed page via APPLaunch and physical LCD, and preserve device identity, channels and history.

- Add Settings → Scope / path hash with per-profile region scope, explicit unscoped mode, 1/2/3-byte outgoing path hashes and reset to preset (issue #7). Apply before startup adverts after restarting.
- Preserve per-channel overrides, show the active radio’s scope while saved changes await restart, and include validated overrides in encrypted backups.
- Document settings controls, defaults, scope inheritance and firmware path-size compatibility.

## 0.1.27 — 2026-11-21

- Publish to GitHub and the Cardputer app store (submission #629); verify both live registry versions and package SHA-256 checksums. Pass 126 local/ARM64 and GitHub CI tests; install/open through APPLaunch and preserve existing identity, channels and history.

- Release the driver’s transmit-buffer ownership before restoring receive mode after a rejected or failed send, including hourly budget exhaustion. Add a regression test ensuring SetTx is skipped and RX delivery remains enabled.

## 0.1.26 — 2026-11-21

- Remove fixed message, advert and repeater-request cooldowns (issue #5).
- Allow burst conversations within a persistent 10% rolling-hour European airtime budget, calculated from actual physical packet lengths and including ACKs/retries. Preserve Japan’s physical radio guards.
- Keep the airtime ledger separate from identity backups; retain reception when the transmit budget is exhausted.
- Pass 125 local/ARM64 tests, install through APPLaunch, and send three short #testing messages without a cooldown; verify identity, channels and existing history remain intact.

## Documentation updates — 2026-11-20

- Clarify that current MeshZero defaults background operation off and releases the radio about ten seconds after exit; uninstalling is not normally required.
- Explain MeshCore's service-state detection can still produce a false warning after hardware release, and distinguish a temporary service stop from optional startup changes.

## 0.1.25 — 2026-11-20

- Publish the physically confirmed correction to GitHub and the app store; verify both store registries against the tested package checksum.

- Give Public a compact vector globe in Chats and its chat header, distinct from hashtag channels (#), private channels (lock) and direct messages (@).

## 0.1.24 — 2026-11-20

- Publish the APPLaunch/LCD-verified release to GitHub and the app store; verify global and China registry package checksums.

- Replace Join with a channel-type selector for Hashtag, Private and Public, showing only the required fields and defaulting to Hashtag on every visit.
- Accept firmware-compatible 16-byte private channel keys as 32 hex characters or Base64; mask key entry and clear it when leaving the form.
- Reject zero/Public keys, name-derived keys, ambiguous names and duplicate channel-key subscriptions. Preserve existing history when reopening an already-joined private key.
- Distinguish public/hashtag channels with a # marker, private channels with a compact vector lock, and DMs with @ in Chats; mark private chat headers too.
- Include private channels in encrypted full backups and validate them on restore; keep older public/hashtag-only backups compatible.
- Verify private group encryption/decryption against independent firmware-format packets without transmitting private-channel test traffic.

## 0.1.23 — 2026-11-20

- Publish the tested map/GPS revision to the Cardputer app store; verify the global and China listings against the tested package checksum.

- Add a compact Map tab with north-up offline radar, two distance rings, coloured node markers, zoom/auto-fit, selection and node details.
- Read CAP GPS at 115200 baud without receiver commands; validate NMEA checksums/fixes, restore UART settings at exit, and avoid active GPS daemons or serial consoles.
- Use fresh GPS locally, label a recent lost fix, and support a manually saved fallback position; never infer distance from signal strength or plot missing coordinates.
- Mark older node positions, retain verified-advert receive times and last-leg RSSI/SNR, and keep all location-free nodes in Nodes.
- Add opt-in GPS broadcasting in Settings, off by default with Cancel-first confirmation. Include fresh fixes in adverts, send at most every 15 minutes automatically, and respect regional airtime cooldowns.
- Never broadcast the manual fallback; recheck sharing/fix availability immediately before actual location-advert transmission and cancel queued adverts when disabled.
- Keep five centred tabs and the battery icon within the existing header. Document map controls and location-sharing privacy.

## 0.1.22 — 2026-11-20

- Open channel options with Backspace in Chats: mute/unmute notifications, set an optional scope override, clear history or leave, with Cancel-first destructive confirmations.
- Keep muted-channel messages and unread counts while suppressing their chime and toast.
- Apply scope overrides to individual channel packets without changing the node default, other channels or adverts; display the effective scope in chat.
- Add Settings → Backup / restore for password-encrypted, authenticated backups of identity, settings, conversations, messages, nodes and saved repeater passwords.
- Validate backups before confirmation, save an encrypted pre-restore recovery copy, stop the radio before replacing data transactionally, and restart with a visible result.
- Keep secrets masked, use private local files and exclude backup files from Git. Backup files are not firmware identity exports.

## 0.1.21 — 2026-11-20

- Publish the APPLaunch/LCD-verified revision to GitHub and the app store; verify global and China registry checksums. Preserve the test device's existing identity, channels, messages and US radio profile.

- Add an opt-in Scotland / ScotMesh preset following the community wiki: UK/EU radio settings, 3-byte path hashes and default flood scope sco.
- Apply firmware-compatible scope transport codes to channel floods and startup/manual flood adverts before transmission; retain existing settings for other regions.
- Document Scotland setup and the current lack of per-channel scope overrides.

## 0.1.20 — 2026-11-20

- Submit the tested revision to the app store and refresh its listing with channel leaving, identity transfer and updater progress.

- Leave a channel with Backspace in Chats, with a Cancel-first confirmation before removing its local messages and radio subscription.
- Keep Public left across restarts and allow rejoining it from Join.
- Add Settings → Identity import/export using MeshCore firmware's 128-character expanded private-key format, including conversion of existing seed identities without changing their public key.
- Mask imported keys, preview the resulting public key before replacement, export only to an owner-readable local file, and retain the previous identity for restoration.
- Restart after identity replacement while preserving the selected data directory, channels, messages and saved repeater credentials.

## 0.1.19 — 2026-11-20

- Separate updater connection, download, checksum, authentication, package validation, dependency retrieval and installation stages.
- Stream package downloads to disk with received/total MiB, percentage when size is known, a progress bar and live elapsed time.
- Show APT's reported installation progress instead of a single static Installing message.
- Record per-stage durations and outcomes in a bounded private local update.log; retain installer diagnostics and total installation time in the privileged installer log.
- Preserve both checksum checks, package identity/version checks and downgrade protection.
- Use private on-disk download and installer caches instead of keeping package copies in the Zero's RAM-backed /tmp.

## 0.1.18 — 2026-11-20

- Ask whether to save a repeater password after entry, with No selected by default.
- Save only after a successful authenticated status request; encrypt credentials locally with a private device-local key and reuse them by repeater public key.
- Allow Backspace on repeater confirmation/status screens to forget the saved password; failed requests do not replace credentials.
- Publish the user-tested startup advert, immediate Tab navigation, message chime fix and repeater status features to the app store.

## 0.1.17 — 2026-11-20 — test build

- Send one flood advert after startup radio/update checks and any update decision are complete.
- Switch pages immediately with Tab, preserving chat and Join drafts.
- Fix silent short message chimes with a longer stereo chime and speaker wake-up lead-in.
- Label repeaters in Nodes and add Request Status confirmation and a masked, unsaved repeater password.
- Display reported battery voltage with a marked single-cell Li-ion charge estimate, uptime, noise floor, last SNR and repeater UTC clock where supported.
- Hold this revision out of the app store for user testing.

## 0.1.16 — 2026-11-19

- Check GitHub's latest stable release once at startup without blocking radio initialization or keyboard input.
- Offer Update / Later when a newer complete release exists, with Update selected by default; reuse the verified download and installation flow.
- Quietly continue offline or if the release check fails; cancel the checker on exit and preserve drafts when dismissing the prompt.

## 0.1.15 — 2026-11-19

- Open the focused top tab with X or Fn+X (Down), as well as Enter, without changing message typing.
- Honor APPLaunch Settings → Screen → DarkTime, including Never, while keeping the radio listening.
- Wake the display on the first keypress without activating a control or sending a message; restore the backlight on normal exit.
- Play a short chime for newly received channel messages and DMs, respecting system volume/mute. Add Settings → Message sound to turn it off.
- Suppress duplicate-packet chimes and collapse rapid notification bursts; stop playback when the app closes.

## 0.1.14 — 2026-11-19

- Add the Slovakia community preset: 869.618 MHz, BW62.5, SF7, CR4/5 and 2-byte path hashes.
- Use the existing conservative European power and airtime policy; keep the selected profile unchanged until the user chooses another one.


## 0.1.13 — 2026-11-19

- Store-compatible MeshZero background-service warning, with the SSH stop command, Okay to recheck and Esc to exit.
- Keep the CAP unopened while MeshZero is active or its state cannot be checked.
- Remove automatic service stopping and its rejected sudoers permission file.

## Documentation updates

- Recommend the approved Cardputer app-store installation first, with share code MCZR and a direct listing link.
- Clarify the available store version and newer GitHub-only MeshZero handoff feature.

## 0.1.12 — 2026-11-19

- Released on GitHub; the store candidate remains v0.1.11 pending approval of the exact-unit stop permission’s install location.
- Check MeshZero’s system service before initializing the CAP.
- Show a single Okay notice when MeshZero is running; stop its service and verify shutdown before opening the radio.
- Keep startup responsive during service checks and prevent radio initialization if the handoff fails.
- Package a narrowly scoped permission for radio users to stop only meshzero.service, without a password prompt.


## 0.1.11 — 2026-11-18

- Compact, centered Chats / Join / Nodes / Settings tabs with the current section highlighted.
- Show a fuel-gauge battery icon at the top right, without percentage text.
- Poll battery state away from keyboard handling to keep typing responsive.
- Remove the grey/no-echo legend from the chat footer.


## 0.1.10 — 2026-11-18

- Scrollable regional radio picker with experimental Japan and additional community presets.
- Preserve existing US/EU settings and per-region coding-rate overrides.
- Configure community path-hash widths for Canada, Australia, New Zealand and Czechia.
- Japan: 13 dBm, RSSI-based clear-channel checks, 4-second airtime cap and 50 ms TX spacing, including automatic packets.
- Detect current CAP antenna-switch hardware and legacy CAPs without an I²C expander; verify the SPI radio signature.
- Document hardware coverage and regional limitations.


## 0.1.9 — 2026-11-18

- Muted dark grey unconfirmed-message dots so green confirmations stand out.
- Updated app store listing for the first public store submission.


## 0.1.8 — 2026-11-18

- Small green/red message indicators; recognize matching zero-hop radio echoes.
- Settings updater downloads and verifies GitHub releases and preserves local data.
- Public installation instructions using curl or wget directly on the device.
- Remove device-specific details from documentation, fixtures, build paths, and history.


## 0.1.7 — 2026-11-18

- Faster typing through vectorized pixel conversion, partial screen updates,
  cached composition, and keyboard-triggered redraws.
- Outgoing message indicators for transmission, matching returned broadcasts,
  and acknowledged direct messages.
- Persistent confirmation metadata and backward-compatible database migration.
- Keep notifications clear of the draft field.

## 0.1.6 — 2026-11-18

- Cache glyph measurements and message layout for responsive long conversations.

## 0.1.5 — 2026-11-18

- Compact inbox and inline `Name: message` chat layout.
- Display the local node name on outgoing messages.
- Offline color emoji with support for joined sequences, flags, and skin tones.
- Remove redundant channel markers and successful-send labels.

## 0.1.4 — 2026-11-18

- Configurable coding rate, saved separately for each radio profile.
- Apply active coding-rate settings to transmit cooldown calculations.

## 0.1.3 — 2026-11-18

- Updated app icon.
- Prefilled hashtag entry and normalized duplicate leading hashtags.

## 0.1.2 — 2026-11-18

- Reliable LCD refresh through shared framebuffer mapping.
- Avoid unnecessary redraws while idle.

## 0.1.1 — 2026-11-18

- Correct native keyboard symbol mapping and radio sync-word programming.

## 0.1.0 — 2026-11-18

- Initial standalone Cardputer Zero/SX1262 client.
- Combined channels and direct messages, saved history, node discovery, and
  US/EU radio profiles.
