# Bahasa domain

| Istilah | Arti dalam OXII | Jangan samakan dengan |
|---|---|---|
| Tenant | batas kepemilikan data dan policy workspace | akun pengguna |
| Workspace | ruang kerja yang dipilih pengguna dalam tenant | database terpisah yang diasumsikan tanpa bukti |
| SKU | kode produk unik dalam cakupan tenant yang ditetapkan | nama tampilan |
| Stok fisik | unit yang tercatat tersedia di lokasi | unit yang bebas dijual setelah reservasi |
| Reservasi | penahanan kuantitas untuk transaksi tertentu | pengurangan stok fisik |
| Mutasi stok | perubahan fisik yang memiliki alasan dan referensi | snapshot analitik |
| Order | niat transaksi dengan baris dan harga saat konfirmasi | pembayaran yang sudah diterima |
| Proposal | payload aksi yang belum dijalankan | keputusan atau hasil |
| Versi proposal | revisi berurutan dari payload aksi | nomor UI yang boleh diubah klien |
| Approval | keputusan manusia atas versi dan hash payload tertentu | izin umum atau persetujuan ulang implisit |
| Job | unit pekerjaan asinkron dengan pemilik dan idempotency | hasil eksternal yang sudah pasti |
| Outcome | pengukuran setelah aksi pada jendela yang dinyatakan | keberhasilan job |
| Provenance | asal, waktu, tenant, versi dan transformasi data | sitasi dekoratif |
| Abstain | menolak menyimpulkan karena bukti atau izin tidak cukup | error sistem yang disembunyikan |

Gunakan istilah ini konsisten pada schema, API, event, antarmuka, dan log.

[Daftar bagian](README.md)
