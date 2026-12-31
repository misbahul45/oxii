# Klasifikasi data

| Kelas | Contoh | Penyimpanan/pengiriman | Batas akses | Logging |
|---|---|---|---|---|
| Public | Landing content dan dokumentasi umum | Boleh dikirim tanpa sesi | Pengunjung, `USER`, dan `ADMIN` | Tidak sensitif |
| Platform metadata | Email akun, role, status, nama bisnis, subscription, dan usage summary | PostgreSQL platform-scoped | `ADMIN` untuk operasi platform; `USER` untuk ringkasan sendiri | ID referensi tanpa payload privat |
| Business operational | Katalog, order, stok, metric, dan business profile | PostgreSQL business-scoped | `USER` pada bisnis sendiri; `ADMIN` hanya dengan grant yang sah | ID referensi dan ringkasan |
| Personal/customer | Nama, kontak, dan conversation | Business-scoped dengan akses minimal | `USER` pada bisnis sendiri; bukan dashboard ADMIN biasa | Redaksi dan masking |
| Confidential business | Harga biaya, finance, proposal, dan policy | Enkripsi transport dan storage sesuai platform | `USER` pada bisnis sendiri; bukan dashboard ADMIN biasa | Tidak log nominal/payload bila tidak perlu |
| Derived AI data | Embeddings, memory, summaries, dan checkpoints | Business/purpose scoped dengan retensi sesuai sumber dan consent | `USER` pada bisnis sendiri; bukan dashboard ADMIN biasa | Metadata run yang disamarkan |
| Credential/secrets | Session signing secret, API key, dan webhook secret | Server-only secret store/environment | Tidak ada akses client `USER` atau `ADMIN` | Tidak pernah ditulis ke log |
| Support dan audit | Ticket metadata dan audit platform | Platform-scoped dengan redaksi | `USER` untuk tiket sendiri; `ADMIN` untuk scope platform | Tanpa secret atau konten privat yang tidak perlu |

Dashboard ADMIN hanya menerima metadata yang diperlukan untuk operasi platform. Akses ke kelas data privat memerlukan otorisasi eksplisit, scope, expiry, revocation, dan audit. Output turunan mewarisi sensitivitas sumber sampai ada transformasi dan keputusan eksplisit.

[Daftar bagian](README.md)
