# Provenance and dependencies

- Adapted from the private OZKIU source snapshot at commit `5d66916` and its configuration/bootstrap preparation patch. The Community CLI excludes chess, web, audio and historical deployment code; it has a new local-only HTTP client and isolated tests.
- The included Python code uses only Python standard-library modules. Python itself is separately installed.
- Ollama and the selected model (default `qwen3:0.6b`) are separately obtained and not bundled. Review their applicable software and model terms before redistribution; do not assume model weights share the project's eventual license.
- GitHub Actions references separately maintained checkout and setup-python actions; their implementation is not bundled.
- No third-party chess datasets, JavaScript bundles, audio, model weights, private history, credentials or family profiles are included.
- Maintainer must confirm rights in the selected source before making a public release.
