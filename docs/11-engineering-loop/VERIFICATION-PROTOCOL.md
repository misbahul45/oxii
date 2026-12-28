# VERIFICATION-PROTOCOL

Jalankan perintah dari [tabel verifikasi di AGENTS](../../AGENTS.md) dalam container Compose. Gunakan `bun run check` untuk code umum. Jalankan contract verify untuk OpenAPI, integration untuk DB/Redis/jobs, smoke untuk lintas stack, dan E2E untuk alur user.

Tuliskan command, konteks Docker, exit code, jumlah test, dan kegagalan aktual. Tandai setiap item `passed`, `failed`, `not run` dengan alasan, atau `blocked` dengan alasan. Jangan menyebut check lulus bila output tidak tersedia. Tes mock membuktikan fixture, bukan live integration.

Uji DB memakai PostgreSQL, tidak diganti SQLite. Periksa revisi head, metadata schema, policy, role yang dipakai, dan data disposable. Jangan reset database.

[Daftar bagian](README.md)
