# State antarmuka

| State | Tampilan | Aksi pengguna |
|---|---|---|
| loading | skeleton yang sesuai layout; kontrol submit terkunci untuk command sama | menunggu atau membatalkan jika aman |
| empty | alasan kosong, sumber yang belum ada, satu tindakan awal | membuat/mengimpor data jika punya izin |
| success | hasil dan provenance atau status tersimpan | lanjut ke langkah berikut yang diizinkan |
| invalid | field error dekat input dan summary bila banyak error | koreksi input; draft dipertahankan |
| forbidden | akses ditolak tanpa membocorkan data | kembali atau meminta role yang sesuai |
| not found | objek tidak ditemukan atau tidak dapat diakses dengan pesan yang sama | kembali ke daftar |
| conflict/stale | versi, alasan stale, nilai terakhir yang diketahui | refresh, compare, lalu submit versi baru |
| retryable error | tindakan belum dipastikan; ada ID request/job | cek status sebelum mencoba ulang |
| unknown outcome | side effect mungkin terjadi | jangan tampilkan tombol retry buta; periksa status/reconcile |
| offline | draf lokal hanya jika aman dan diberi status belum tersimpan | retry setelah jaringan pulih dengan key yang sama |

Untuk aksi berisiko, dialog review menunjukkan dampak, sumber, versi, approver, expiry, dan hasil setelah commit. Jangan menganggap klik tombol sebagai bukti server menerima atau menyelesaikan tindakan.

[Daftar bagian](README.md)
