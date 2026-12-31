# Pengelolaan secret

Secret hanya dibaca oleh komponen server yang membutuhkannya. API key, database URL, session signing key, webhook signing secret, dan provider credentials tidak masuk `NEXT_PUBLIC_*`, response, trace, fixture, URL, atau git.

Local `.env` file tidak dilacak dan hanya untuk development. CI dan production memakai secret facility lingkungan yang ditetapkan deployment. Rotasi mencakup pembaruan credential, deploy kompatibel, verifikasi provider, dan pencabutan nilai lama.

QStash receiver wajib memverifikasi signature sebelum memproses body. Payment webhook memakai secret terpisah per provider dan environment. Jangan melemahkan verifikasi pada fallback lokal atau sandbox. Error dan observability menyensor secret serta token. Jika secret terpapar, blokir penggunaan, rotasi, cari sink yang terdampak, dan catat insiden tanpa menyimpan nilai secret.

[Daftar bagian](README.md)
