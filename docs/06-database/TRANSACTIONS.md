# TRANSACTIONS

Transaksi menyimpan perubahan database yang membentuk satu hasil bisnis. Hindari panggilan jaringan, LLM, atau QStash di dalam transaksi. Tulis event outbox dan perubahan domain dalam commit yang sama setelah tabel outbox diaktifkan oleh kontrak fitur.

| Alur | Batas atomik yang dirancang | Kondisi konflik |
|---|---|---|
| Konfirmasi order dan stok | Status draft ke confirmed, item tetap valid, reservasi, update saldo | Status sudah berubah atau update saldo nol baris |
| Pelepasan reservasi | Status active ke released dan pengurangan reserved | Reservasi bukan active; idempotensi menghasilkan no-op |
| Fulfillment | Reservasi active ke consumed, perubahan saldo fisik/reserved, bukti fulfillment | Stok atau status tidak sesuai |
| Pembayaran | Payment dan transaksi kas dengan referensi sumber yang sama | Referensi unik sudah dipakai atau jumlah tidak valid |
| Refund | Catatan refund dan koreksi keuangan; jangan mengedit payment asal | Refund kumulatif melebihi pembayaran |
| Penerimaan pembelian | Penerimaan, mutasi stok dan transaksi keuangan terkait | Baris penerimaan duplikat atau jumlah melebihi sisa pesanan |
| Transfer stok | Mutasi sumber dan tujuan dalam urutan lokasi tetap | Stok sumber tidak cukup |
| Koreksi finansial | Transaksi koreksi append-only dan referensi asal | Koreksi untuk sumber yang sama sudah ada |
| Persetujuan | Keputusan dengan versi usulan dan aktor saat ini | Versi/otorisasi sudah kedaluwarsa |
| Eksekusi alat | Klaim idempotensi, audit, status eksekusi dan outbox | Klaim telah dimiliki atau kebijakan berubah |
| Impor dan rekonsiliasi | Baris tervalidasi, hasil upsert dan cursor sumber | Fingerprint input sama atau versi cursor basi |

Implementasi layanan tetap di luar fondasi ini. Rancangan tabel di [desain relasional](DESIGN-ONLY-RELATIONS.md) menjadi tempat keputusan kolom untuk alur yang belum diterapkan.

[Daftar bagian](README.md)
