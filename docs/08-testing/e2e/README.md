# Rencana browser E2E

Gunakan browser/container baru, akun sintetis, dan stack Docker. Setiap skenario menyebut actor, tujuan, precondition, fixture, feature, service, navigasi, UI state, efek API/DB/event/audit, jalur gagal, recovery, cleanup, serta lokasi automation.

| ID | Alur | Pemeriksaan khusus |
|---|---|---|
| E2E-001 | registrasi hingga dashboard pertama | verifikasi email dan tenant terbentuk satu kali |
| E2E-002 | produk hingga penjualan selesai | harga snapshot dan stok konsisten |
| E2E-003 | stok rendah hingga pengadaan selesai | receipt baru menambah stok |
| E2E-004 | lead menjadi pelanggan | percakapan tertaut ke customer pilihan |
| E2E-005 | kampanye hingga evaluasi | draft tidak mengirim pesan sebelum approval |
| E2E-006 | ingest dokumen hingga jawaban bersitasi | versi aktif dan kutipan dibuka |
| E2E-007 | snapshot hingga perbandingan scenario | data live tidak berubah |
| E2E-008 | penolakan approval dan revisi | approval versi lama tidak berlaku |
| E2E-009 | cegah eksekusi ganda | satu idempotency key memberi satu efek |
| E2E-010 | isolasi dua tenant | response, UI, dan asset tidak bocor |
| E2E-011 | recovery integrasi gagal | status unknown direkonsiliasi sebelum retry |
| E2E-012 | emergency stop automation | job queued berhenti sesuai policy |
| E2E-013 | enforcement izin tim | operator tidak dapat approve/akses yang dilarang |
| E2E-014 | feedback outcome | window, bukti, dan hasil tersimpan |
| E2E-015 | permintaan lifecycle privasi | identitas dan cakupan diverifikasi; audit tersimpan |
| E2E-016 | cancel order dan release stok | pelepasan reservasi hanya satu kali |
| E2E-017 | pembayaran parsial dan pemenuhan | status saldo/pesanan mengikuti kontrak |
| E2E-018 | rekonsiliasi import duplikat | konflik terlihat sebelum apply |
| E2E-019 | interupsi sesi dan recovery | refresh tidak menggandakan pengiriman |
| E2E-020 | koreksi finance dan audit | pembalikan menyimpan referensi dan alasan |

Semua skenario 20 di atas adalah rencana. E2E aktual 2/2 yang dilaporkan pada sesi ini tidak mewakili seluruh cakupan tersebut.

[Matriks cakupan](../TEST-COVERAGE-MATRIX.md)

[Pengujian](../README.md)
