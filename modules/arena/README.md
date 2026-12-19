# OZKIU Arena 1.3

[Español](README.es.md)

An optional, self-hosted game module for OZKIU and OZKIU Community. Play at home on one device, across a trusted local network, or against lightweight offline computer opponents. Arena does not require Ollama, a cloud AI service, Stockfish, Pi-hole, or third-party Python packages.

## Games and modes

| Game | Players |
| --- | --- |
| Chess, English draughts, naval battle, four-in-a-row, tic-tac-toe, Reversi | 2 |
| Double-six dominoes | 2–4 |
| Family trivia, Color Change (original color-and-number card game) | 2–6 |

- **Network:** create a room, share its eight-character code, and join from other devices with distinct player names. The host starts once the minimum number of players joins. No new players can join an active match.
- **Shared device:** pass the device between players. Chess and draughts rotate the board for the next player; private hands, fleets and questions are hidden during handoffs until the next player confirms.
- **Solo:** all nine games support easy, normal and hard computer opponents. Cards and trivia support up to five opponents; dominoes supports up to three. Opponents use local game-specific heuristics. Trivia opponents simulate answers based on difficulty.
- **Timed trivia:** choose 15, 30, 45 or 60 seconds (default 30). The next player accepts before the question appears. The server enforces the deadline, including after refreshing. An expired question yields no points.
- Match results, room wins and accepted rematches are persisted in SQLite. The same browser can recover its most recent room until it creates or joins another one.

## Quick start (no administrator privileges)

Requires Python 3.11+ and a modern web browser. From the repository root:

```sh
cd modules/arena
python3 server.py
```

Open http://127.0.0.1:8096/arena/ on the same computer. Stop the process with Ctrl+C.

The server binds to loopback only. For a persistent multi-device installation, a trusted administrator must configure an HTTPS reverse proxy restricted to the household LAN. Community does not ship the personal portal or automatically configure Nginx. Never expose Arena directly to the public Internet.

## Optional installation on a compatible full OZKIU deployment

Requires Linux, Python, systemd, Nginx and an existing OZKIU HTTPS server block with server-level access controls. Review the installer first. It verifies its embedded payload, runs game tests and aborts if the expected configuration cannot be identified.

```sh
cd modules/arena
bash instalar_ozkiu_arena.sh --verificar
sudo bash instalar_ozkiu_arena.sh
```

Open https://ozkiu.local/arena/ (or https://ozkiu/ if that hostname resolves, with the /arena/ path).

The installer:
- installs files in /opt/ozkiu-arena and a restricted systemd service;
- stores game data under /var/lib/ozkiu-arena;
- proxies only /arena/ through the existing HTTPS server and preserves its access controls;
- does not install packages or modify DNS, Pi-hole, voice, or the existing portal backend;
- backs up the prior application before updating and attempts rollback if deployment fails.

This installer targets an existing compatible deployment, not a fresh OS installation.

## Architecture and privacy

| Component | Responsibility |
| --- | --- |
| games.py | Rules, legal moves, scoring and player-specific views |
| bots.py | Lightweight offline opponents |
| server.py | Loopback HTTP API, room credentials, validation, persistence and deadline enforcement |
| app.js, index.html, style.css | Responsive browser interface and state polling |
| ozkiu-arena.service.txt | systemd service reference; the installer embeds the actual service unit |

Clients poll the server approximately once per second. Each browser receives room-specific bearer credentials; opponents' hands and fleets are omitted from their network views. The shared-device mode protects against accidental viewing, not a person with developer tools or device access. Rooms are not full user accounts and game history is not encrypted. Do not commit generated data, credentials or personal records.

## Verification and development

Run these from the repository root:

```sh
python3 -m unittest discover -s tests -v
cd modules/arena
bash instalar_ozkiu_arena.sh --verificar
node --check app.js
```

The root test runner invokes Arena's four unit-test suites and HTTP integration test. The installer validation runs the same suites against its embedded payload without changing services. For contributors, test_ui_shared.js exercises browser logic using a simulated DOM with a test server listening on loopback port 18096; it is not a visual browser test. Node.js is optional for development only.

## Service management and removal

```sh
systemctl status ozkiu-arena --no-pager
journalctl -u ozkiu-arena -n 50 --no-pager
```

To remove Arena while keeping its match history, have a trusted administrator remove only the include of /etc/nginx/ozkiu-arena-location.conf from the existing HTTPS server, validate and reload Nginx, disable and stop ozkiu-arena.service, remove its unit, snippet and application directory, then run systemctl daemon-reload. Preserve /var/lib/ozkiu-arena. Do not restore the entire original HTTPS configuration if unrelated network configuration has changed since installation.

## Current limitations

Arena is an experimental module: it has 36 original trivia questions, automatic naval fleet placement and basic game-specific computer strategies. It does not integrate existing family profiles or provide global rankings, account authentication, or cloud synchronization. Automated engine, HTTP and simulated-interface tests have been run; real multi-device deployment, clean-system installation and visual browser testing remain to be validated. No performance or cloud-service availability guarantee is implied.
