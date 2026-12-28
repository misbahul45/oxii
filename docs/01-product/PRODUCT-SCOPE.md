# Ruang lingkup produk

Setiap feature group memiliki prioritas R1–R4 dan status penyampaian yang terpisah. Prioritas menyatakan nilai produk. Status menyatakan keadaan pekerjaan. Keduanya tidak menjamin implementasi aktif.

| Klasifikasi nilai | Arti |
|---|---|
| R1 | fungsi inti yang dibutuhkan untuk operasi produk |
| R2 | kemampuan operasional tambahan |
| R3 | kemampuan lanjut yang bergantung pada data berkualitas |
| R4 | eksperimen atau riset yang harus melewati evaluasi |

| Status pengiriman | Arti |
|---|---|
| CORE | ada minimum capability yang bisa dipakai dan diverifikasi |
| EXTENDED | memperluas fungsi yang sudah bisa dipakai |
| ADVANCED | memerlukan data, policy, atau integrasi lebih matang |
| EXPERIMENTAL | belum dijanjikan sebagai hasil stabil |
| EXTERNAL_DEPENDENCY | menunggu provider, credential, atau kontrak pihak luar |
| DEFERRED | tidak masuk tahap saat ini |
| BLOCKED | ada dependensi atau keputusan terbuka yang nyata |

## Minimum capability

Setiap group yang disebut CORE memiliki entry point, tujuan pengguna, input tervalidasi, aturan, hasil bermakna, persisted state bila relevan, jalur gagal, recovery, dan bukti verifikasi. Mockup statis, tombol mati, dan jawaban palsu bukan capability inti.

Capability lanjutan boleh punya versi awal deterministik. Contohnya snapshot versi untuk digital twin, perhitungan what-if deterministik untuk sandbox, relasi scoped PostgreSQL untuk knowledge graph, feedback terstruktur untuk learning, dan pratinjau tervalidasi untuk multimodal.

Tingkat kematangan di [model maturity](BUSINESS-MATURITY.md) tidak menjadi urutan wajib bagi fitur manual. Task tetap mengikuti hard dependency domain dan kontrak.

Daftar 39 group dan dependency ada di [feature registry](../registry/features.json). Roadmap kerja ada di [implementation tasks](../registry/implementation-tasks.json).

[Daftar bagian](README.md)
