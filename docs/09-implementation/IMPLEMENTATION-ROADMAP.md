# IMPLEMENTATION-ROADMAP

## Prioritas SaaS dua peran

Ikuti [alokasi aktif](../10-project-management/MASTER-TASK-ALLOCATION.md) dan [papan proyek](../10-project-management/PROJECT-BOARD.md). D1 menyiapkan identitas, bisnis dan konfirmasi USER. D3 menyiapkan langganan dan ADMIN. D2 menangani operasi bisnis. PM memvalidasi konteks agen lalu mengintegrasikan fitur AI setelah kontrak tersedia. Pensiunkan pemilihan workspace dan kolaborasi tim.

## Riwayat sebelum migrasi


Urutan fase memberi dependency baseline, bukan jadwal atau waterfall. Penempatan feature group dan daftar cerita/task per fase diturunkan dari `features.json`; peta setiap pasangan cerita-task ada di [backlog lintas fase](../10-project-management/STORY-TASK-PLAN.md). Tim dapat mengerjakan rancangan dan validasi kontrak paralel setelah bentuk data disepakati, tetapi tidak boleh menghubungkan runtime sebelum provider memenuhi readiness pada registry.

| Fase | Tujuan | Exit |
|---|---|---|
| [0. Fondasi](phases/0.md) | Requirements, domain, schema, BDD, governance dan indeks | Foundation dan bukti database ditinjau; semua relasi registry valid di Docker; blocker dan owner tercatat; manager menerima gerbang. Tidak ada fitur bisnis dimulai pada tahap ini. |
| [1. Identitas dan aktivasi](phases/1.md) | FG-01, FG-02, FG-03, FG-04, FG-33 core, FG-36 core | Auth siap sebelum workspace; workspace siap sebelum onboarding, team dan consent; akses lintas tenant ditolak; recovery dan audit ada |
| [2. Operasi inti](phases/2.md) | FG-13, FG-12, FG-14, FG-10, FG-15, FG-16, FG-11 | Catalog/customer/finance dapat berjalan paralel sesudah workspace; order wiring menunggu reservation receipt; stok tidak negatif; transaksi dan ledger dapat direkonsiliasi |
| [3. Visibilitas](phases/3.md) | FG-05, FG-17, FG-18 | Kontrak order dan finance ledger siap; metric source/version dapat direproduksi; snapshot terikat waktu dan tenant scope teruji |
| [4. Pengetahuan](phases/4.md) | FG-25, FG-26, FG-27, FG-28 | Ingestion tervalidasi; relationship dan memory menunjuk evidence versi sumber; scope, retensi, pencabutan serta penghapusan teruji |
| [5. Operasi agen](phases/5.md) | FG-06, FG-20, FG-21, FG-22, FG-23, FG-24, FG-34 | Policy dan proposal dapat disiapkan paralel; approval mengikat versi/aktor; execute idempotent dan hanya melalui policy; outcome punya bukti execution dan metric |
| [6. Pertumbuhan](phases/6.md) | FG-07, FG-08, FG-09, FG-19 | Snapshot baseline tervalidasi; target dan anggaran eksplisit; sumber kompetitor jelas; perbandingan simulasi deterministik tanpa efek transaksi |
| [7. Konektivitas](phases/7.md) | FG-31, FG-32, FG-35 | Consent scope, katalog, checksum, dedupe, rekonsiliasi dan retry teruji; provider eksternal tidak dianggap tersedia tanpa acceptance |
| [8. Adaptasi dan platform](phases/8.md) | FG-29, FG-30, FG-37, FG-38, FG-39 | Learning reviewable; usage/billing dapat direkonsiliasi; support/admin dibatasi, dapat dicabut dan diaudit |
| [9. Pengerasan](phases/9.md) | Cross-module test, security, accessibility, performance, AI evaluation, reliability dan release | Semua release gate untuk scope terpilih punya bukti aktual; risiko diterima manager; backup/restore dan observability terbukti |

Slice awal yang disarankan adalah replenishment stok berbantuan AI yang tetap memerlukan persediaan nyata: FG-13 catalog → FG-14 inventory → FG-15 procurement receipt, kemudian metric/order context dan FG-21/22/23 untuk proposal, approval, serta eksekusi terbatas. Mulai hanya setelah dependency minimum untuk slice tersebut siap; jangan membangun jalur eksekusi semu. Detail edge dan readiness ada di [dependency matrix](FEATURE-DEPENDENCY-MATRIX.md).

[Daftar bagian](README.md)
