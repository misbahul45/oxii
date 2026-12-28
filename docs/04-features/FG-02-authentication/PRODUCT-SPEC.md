# FG-02 · Spesifikasi produk

## Masalah dan hasil

pemilik perlu mendaftarkan email dan sandi. Hasil yang harus diamati adalah **akun menunggu verifikasi email**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-AUT-001](USER-FLOWS.md), aturan [BR-AUT-001](BUSINESS-RULES.md), dan kebutuhan [REQ-AUT-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mendaftarkan email dan sandi dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **email sudah terdaftar** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.

## Alur login pada baseline

Rute `/login` dan `POST /api/v1/auth/login` sudah tersedia pada repository. Alur [UF-AUT-006](USER-FLOWS.md) menambah spesifikasi terhadap perilaku kode tersebut. Kontrak event login tetap usulan karena baseline menulis audit `auth.login`, bukan event `auth.login_recorded.v1`. Status alur yang sudah ada tidak menyatakan verifikasi runtime baru.
