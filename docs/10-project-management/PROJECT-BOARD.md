# Papan proyek

Snapshot penugasan memakai `master` di `c398eeb`. Seluruh 87 tugas sudah mendapat PIC. Fase 0 memiliki bukti teknis dan masih menunggu keputusan PM. Lihat [alokasi tugas](MASTER-TASK-ALLOCATION.md) dan [tinjauan fondasi](../15-handoff/FOUNDATION-REVIEW.md).

## Status resmi dan bukti lokal

Registri fitur mencatat FG-02 dan FG-04 sebagai `IN_REVIEW` serta 37 fitur lain sebagai `NOT_STARTED`. Registri cerita masih mencatat 87 cerita sebagai `NOT_STARTED`. Tabel ini mengarahkan tinjauan per PIC berdasarkan kode di baseline dan bukti uji yang tersedia. Lihat [registri fitur](../registry/features.json) dan [registri cerita](../registry/user-stories.json).

| PIC | Alokasi | Kode atau bukti lokal untuk ditinjau | Tugas lainnya |
|---|---:|---|---:|
| PM | 18 | 16 tugas. KNO-001/002 dan 14 tugas dari COP, ACT, MEM, EXE, SIG, LRN, dan KGR memiliki implementasi API lokal. Uji browser terdahulu mencakup kedua alur Copilot. | 2 |
| D1 | 24 | 9 tugas. AUT-001–006 memiliki kode autentikasi dan hasil uji terdahulu. POL-001, APR-001, dan OUT-001 memiliki potongan backend lokal yang dipakai alur PM. | 15 |
| D2 | 22 | 2 tugas. PUB-001 memiliki landing dan uji navigasi. ANA-001 memiliki perhitungan omzet lokal, sedangkan kontrak ledger FG-10 dan FG-16 masih perlu bukti penyedia. | 20 |
| D3 | 23 | 2 tugas. WSP-001 dan WSP-002 masuk commit `c398eeb` dengan migrasi, router, UI, dan tes. Bukti browser terdahulu menyimulasikan rute BFF. | 21 |
| **Total** | **87** | **29 tugas dengan kode atau bukti lokal yang terpetakan.** | **58** |

Kolom tugas lainnya mencakup pekerjaan yang belum dipetakan ke bukti implementasi dalam snapshot ini. Gunakan tabel alokasi untuk melihat PIC per ID.

## Prioritas tinjauan

| PIC | Tugas yang perlu ditinjau atau disiapkan | Bukti atau celah |
|---|---|---|
| PM | Tinjau KNO-001/002 dan 14 tugas AI dari baseline. Masukkan PER-001/002 setelah FG-28 siap. | Copilot memakai penyedia model simulasi. Alur AI lain memiliki bukti API lokal. Tinjau kesiapan sumber, izin setelah pergantian workspace, dan approval sebelum integrasi. Lihat [matriks eksekusi lokal](../11-engineering-loop/context/CURRENT-EXECUTION-STATE.md). |
| D1 | Tinjau AUT-001–006, lalu bagi bukti per tugas. Lanjutkan TEM-001/002 setelah FG-04 siap. | Pengiriman email langsung belum dibuktikan. Sejumlah tindakan keamanan memakai BFF simulasi di browser dan diuji pada integrasi API. Lihat [rencana uji autentikasi](../04-features/FG-02-authentication/TEST-PLAN.md). |
| D2 | Tinjau PUB-001 dan siapkan PUB-002 untuk bantuan serta privasi. Lanjutkan katalog setelah FG-04 siap. | Landing menyediakan tautan pendaftaran. Route publik `/help` yang ditentukan UF-PUB-002 belum ditemukan di baseline. Lihat [alur penemuan produk](../04-features/FG-01-public-discovery/USER-FLOWS.md). |
| D3 | Validasi WSP-001/002 sesudah FG-02 memenuhi kesiapan pembuktian. Siapkan handoff workspace untuk konsumen. | Head kode `c8e4a1f39b12` dan revisi PostgreSQL Docker `c236ed9b7a01` terukur pada snapshot ini. Koordinasikan migrasi lokal dengan PM sebelum mengulang uji runtime. Lihat [rencana uji workspace](../04-features/FG-04-workspace/TEST-PLAN.md). |

Catat keputusan per tugas dan dependensi yang masih terbuka. Tinjauan kode dan bukti lokal mengikuti [Definition of Ready](DEFINITION-OF-READY.md), [Definition of Done](DEFINITION-OF-DONE.md), dan [register blocker](BLOCKERS.md).

[Daftar bagian](README.md)
