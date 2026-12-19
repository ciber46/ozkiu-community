# OZKIU Community

**Your AI. Your hardware. Your privacy.**

[Español](docs/README.es.md) | [Security](SECURITY.md) | [Provenance](THIRD_PARTY.md)

OZKIU Community is a small, experimental text assistant derived from the OZKIU Raspberry Pi project. It sends chat requests to a separately installed local Ollama instance and stores explicitly saved memories in local SQLite. It uses the Python standard library; no third-party Python packages are required.

## What is included

- Text chat with local inference and short in-session conversation history.
- Explicit, persistent memory: save, list and delete exact entries.
- Local example configuration and a non-destructive bootstrap.
- Automated tests and GitHub Actions checks.
- Optional OZKIU Arena 1.3: nine local games, shared-device play, LAN rooms and offline computer opponents.

The full OZKIU project is separate. Voice, the family portal, chess tutoring, music, device management, network filtering and historical system update scripts are **not included** in this edition. Arena is a separate game module.

## Quick start

Prerequisites: Linux (target: Raspberry Pi 4 / Debian), Python 3.11+ and a separately installed Ollama service listening on the loopback interface. Install Ollama following its official documentation. Downloading a model requires an Internet connection and adequate storage.

```sh
python3 tools/bootstrap.py
ollama pull qwen3:0.6b
python3 main.py --text "Hola OZKIU"
python3 main.py
```

Change the local model in `config/settings.json` if needed. The default endpoint is `http://127.0.0.1:11434`; only literal loopback HTTP addresses are accepted, and redirects and proxies are disabled in the client. This does not independently verify what your Ollama server or model does. Choose a locally installed model, not a cloud model, for local inference.

Memory examples (no running model needed):

```sh
python3 main.py --text "recuerda que me gusta el ajedrez"
python3 main.py --text "que recuerdas"
python3 main.py --text "olvida que me gusta el ajedrez"
```

Memory is stored unencrypted in `memory/ozkiu.db`. It is excluded from Git. Deleting an entry is logical deletion, not secure erasure of the database or backups. This CLI is for a single trusted local user, not a multi-user or public service.

## Optional: OZKIU Arena

Run `python3 modules/arena/server.py` and open `http://127.0.0.1:8096/arena/`. No Ollama model is required. LAN multiplayer requires a reviewed HTTPS reverse proxy restricted to the local network. See [Arena documentation](modules/arena/README.md) for local play, testing and optional installation on a compatible full OZKIU deployment. Do not expose Arena to the public Internet.

## Development

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q core tools tests main.py
```

Tests use temporary directories and a mocked Ollama response; no real model or hardware is required. Local inference was validated on Raspberry Pi 4 using Qwen3 0.6B. Full clean-system installation testing remains pending.

## Editions

OZKIU Community is the public text assistant and optional Arena module, licensed under AGPL-3.0-only. The separate personal edition contains additional household integrations and is not distributed here. Arena operates locally and does not depend on cloud inference. Cloud-model or hosted deployments are not part of this release.

## Roadmap

- Validate clean installation and inference on Raspberry Pi.
- Improve error handling and resource usage for small devices.
- Document memory retention and optional offline voice integration.

## License and status

Copyright (C) 2026 Jesus Nava.

OZKIU Community is licensed under AGPL-3.0-only.
See [LICENSE](LICENSE) for the complete terms.

This is an experimental development preview,
provided without warranty.

The separate private OZKIU product is not
licensed by this repository.
