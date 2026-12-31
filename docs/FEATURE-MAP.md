# OXII · FEATURE-MAP

## Prioritas SaaS dua peran

Ikuti [alokasi aktif](10-project-management/MASTER-TASK-ALLOCATION.md) dan [papan proyek](10-project-management/PROJECT-BOARD.md). D1 menyiapkan identitas, bisnis dan konfirmasi USER. D3 menyiapkan langganan dan ADMIN. D2 menangani operasi bisnis. PM memvalidasi konteks agen lalu mengintegrasikan fitur AI setelah kontrak tersedia. Pensiunkan pemilihan workspace dan kolaborasi tim.

## Riwayat sebelum migrasi


| Fitur | Tujuan | Domain | Fase | Prasyarat |
|---|---|---|---|---|
| [FG-01](04-features/FG-01-public-discovery/README.md) | membuka ringkasan produk | PUB | 1 | — |
| [FG-02](04-features/FG-02-authentication/README.md) | mendaftarkan akun dan masuk dengan email dan sandi | AUT | 1 | — |
| [FG-03](04-features/FG-03-onboarding/README.md) | mengonfirmasi jenis usaha dan target omzet | ONB | 1 | FG-04 |
| [FG-04](04-features/FG-04-workspace/README.md) | memilih ruang kerja berdasarkan slug | WSP | 1 | FG-02 |
| [FG-05](04-features/FG-05-command-center/README.md) | memilih periode ringkasan penjualan | CMD | 3 | FG-17 |
| [FG-06](04-features/FG-06-copilot/README.md) | menanyakan kebijakan retur | COP | 5 | FG-26 |
| [FG-07](04-features/FG-07-strategy/README.md) | menentukan target margin dan tenggat | STR | 6 | FG-18 |
| [FG-08](04-features/FG-08-market-intelligence/README.md) | mencatat harga pesaing beserta sumber | MKT | 6 | FG-04 |
| [FG-09](04-features/FG-09-marketing/README.md) | menyusun kampanye dengan batas biaya | CAM | 6 | FG-07 |
| [FG-10](04-features/FG-10-sales/README.md) | mengonfirmasi dua unit produk dalam pesanan | SAL | 2 | FG-12, FG-14 |
| [FG-11](04-features/FG-11-inbox/README.md) | menautkan percakapan ke pelanggan | INB | 2 | FG-12 |
| [FG-12](04-features/FG-12-customers/README.md) | mencatat nama dan kode pelanggan | CUS | 2 | FG-04 |
| [FG-13](04-features/FG-13-catalog/README.md) | mendaftarkan SKU dan nama produk | PRD | 2 | FG-04 |
| [FG-14](04-features/FG-14-inventory/README.md) | mencadangkan satu unit stok terakhir | INV | 2 | FG-13 |
| [FG-15](04-features/FG-15-procurement/README.md) | mencatat pesanan pembelian ke pemasok | PUR | 2 | FG-13 |
| [FG-16](04-features/FG-16-finance/README.md) | membukukan pengeluaran Rp25000 | FIN | 2 | FG-04 |
| [FG-17](04-features/FG-17-analytics/README.md) | menghitung omzet pesanan terpenuhi per hari | ANA | 3 | FG-10, FG-16 |
| [FG-18](04-features/FG-18-digital-twin/README.md) | membekukan kondisi bisnis per tanggal | TWN | 3 | FG-17 |
| [FG-19](04-features/FG-19-sandbox/README.md) | menguji kenaikan harga sepuluh persen | SIM | 6 | FG-18 |
| [FG-20](04-features/FG-20-proactive-intelligence/README.md) | meninjau sinyal penurunan omzet | SIG | 5 | FG-17 |
| [FG-21](04-features/FG-21-action-center/README.md) | mengajukan perubahan harga beserta alasan | ACT | 5 | FG-04 |
| [FG-22](04-features/FG-22-approval/README.md) | menyetujui versi usulan yang ditampilkan | APR | 5 | FG-21, FG-34 |
| [FG-23](04-features/FG-23-execution/README.md) | menjalankan usulan yang disetujui | EXE | 5 | FG-22 |
| [FG-24](04-features/FG-24-outcome/README.md) | membandingkan hasil tindakan dengan target | OUT | 5 | FG-23, FG-17 |
| [FG-25](04-features/FG-25-multimodal/README.md) | mengunggah foto nota | MED | 4 | FG-04 |
| [FG-26](04-features/FG-26-knowledge/README.md) | menerbitkan revisi panduan retur | KNO | 4 | FG-04 |
| [FG-27](04-features/FG-27-knowledge-graph/README.md) | menautkan produk ke sumber pengetahuan | KGR | 4 | FG-26 |
| [FG-28](04-features/FG-28-memory/README.md) | mengonfirmasi preferensi dengan bukti | MEM | 4 | FG-26 |
| [FG-29](04-features/FG-29-personalization/README.md) | memilih urutan kartu ringkasan | PER | 8 | FG-28 |
| [FG-30](04-features/FG-30-learning/README.md) | mencatat hipotesis dari evaluasi | LRN | 8 | FG-24 |
| [FG-31](04-features/FG-31-integrations/README.md) | mengizinkan koneksi baca katalog | INT | 7 | FG-36 |
| [FG-32](04-features/FG-32-import-sync/README.md) | memeriksa baris impor SKU | SYN | 7 | FG-13 |
| [FG-33](04-features/FG-33-team/README.md) | mengundang anggota dengan peran terbatas | TEM | 1 | FG-04 |
| [FG-34](04-features/FG-34-automation-policy/README.md) | menetapkan batas persetujuan pengeluaran | POL | 5 | FG-33 |
| [FG-35](04-features/FG-35-notifications/README.md) | menandai pemberitahuan sebagai dibaca | NTF | 7 | FG-04 |
| [FG-36](04-features/FG-36-settings-security/README.md) | mencabut izin pemrosesan opsional | SEC | 1 | FG-04 |
| [FG-37](04-features/FG-37-billing/README.md) | memeriksa konsumsi kuota bulanan | BIL | 8 | FG-04 |
| [FG-38](04-features/FG-38-support/README.md) | membuka tiket dengan kode insiden | SUP | 8 | FG-36 |
| [FG-39](04-features/FG-39-administration/README.md) | meninjau permintaan akses dukungan terbatas | ADM | 8 | FG-38 |
