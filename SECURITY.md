# Security

Development preview; use only on a trusted local machine. The core CLI has no web server or device commands. The optional Arena module binds to loopback only; its installer is intended for existing, compatible full OZKIU HTTPS deployments. Review it before running it with privileges. Never expose Arena directly to the Internet. A trusted LAN HTTPS proxy is required for separate devices; game rooms are separated by bearer credentials, not a full user-account or Internet-facing authorization system. Local game records are not encrypted and must not be committed. The HTTP client is restricted to loopback and disables redirects and proxies. The service behind that endpoint and selected model are not independently audited by this client.

Generated configuration and SQLite memory are local, not encrypted, and excluded from version control. Keep the project directory private. Memory deletion is logical, not guaranteed secure erasure. Do not store secrets or sensitive personal information.

Report security issues privately to the maintainer. Do not disclose credentials or personal data in issue reports.
