# Provenance and dependencies

- The Community CLI is a standalone subset of the OZKIU project. The Community CLI excludes the private chess tutor, family portal, audio and historical deployment code; it has a new local-only HTTP client and isolated tests.
- The included Python code uses only Python standard-library modules. Python itself is separately installed.
- Ollama and the selected model (default `qwen3:0.6b`) are separately obtained and not bundled. Review their applicable software and model terms before redistribution; do not assume model weights share the project's eventual license.
- GitHub Actions references separately maintained checkout and setup-python actions; their implementation is not bundled.
- No third-party chess datasets, JavaScript bundles, audio, model weights, private history, credentials or family profiles are included.
- Maintainer must confirm rights in the selected source before making a public release.

- OZKIU Arena 1.3 is an independently included module with original implementations of classic games and a color-and-number card game. It does not bundle third-party artwork, JavaScript libraries or chess datasets. Its web server uses the Python standard library.
