# Security

Please do not open a public issue for a vulnerability. Use [private reporting](../../security/advisories/new) and describe how to reproduce it. Only the latest release is supported.

How updates are protected: `versione.json` is signed with an ECDSA P-256 key, and it holds the SHA-256 of every file in the release. Orbita checks the signature against `/etc/orbita/aggiornamenti.pub`, then the version number, then each checksum, before running anything as root.

Debian security updates are installed automatically.
