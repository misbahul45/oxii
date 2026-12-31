# FG-22 · DATA-MODEL

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

Sumber logis `approval_decisions`. Periksa status fisiknya di [cakupan tabel](../../06-database/TABLE-COVERAGE.md) sebelum menulis migrasi. Data logis harus dapat membuktikan identitas USER, bisnis atau tenant internal, objek tindakan, status keputusan, versi payload, hash integritas, versi kebijakan, waktu kedaluwarsa, autentikasi ulang bila diperlukan, idempotency key, pembatalan, serta referensi audit dan hasil. Periksa versi `approval_decisions` dan kepemilikan dalam batas operasi yang sama. Catat hasil dan bukti audit sebelum mengirim sinyal. Kegagalan membatalkan seluruh perubahan. Tidak ada assignment kepada peran bisnis lain atau hierarki staf.
