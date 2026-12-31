# FG-22 · Aturan bisnis

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

## BR-APR-001

Hanya USER terautentikasi yang memiliki bisnis tempat tindakan berada dapat mengonfirmasi payload. Sistem mengikat keputusan pada identitas USER, bisnis, versi payload, hash integritas, dan versi kebijakan. USER lain dan ADMIN ditolak tanpa efek samping.

Jika versi atau payload berubah saat ditinjau, hentikan proses pada `pending`. Konfirmasi lama tidak berlaku. Jangan terbitkan `approval.approved.v1` sampai USER mengonfirmasi versi baru.

## Invarian

1. Pembacaan dan perubahan dibatasi pada bisnis yang diresolusi server-side dari sesi USER aktif. Klien tidak menentukan bisnis atau identitas konfirmator.
2. Akun suspended, konfirmasi kedaluwarsa, tindakan canceled, payload tidak cocok, atau kegagalan validasi ditolak sebelum commit dan efek eksternal. Penolakan tidak menimbulkan perubahan parsial atau event sukses.
3. Risiko tinggi memerlukan autentikasi ulang. Ambang risiko finansial, masa berlaku, versi payload, dan verifikasi integritas tetap berlaku.
4. Retry dengan idempotency key sama tidak menggandakan efek. Eksekusi berulang atau bersamaan mengembalikan hasil sebelumnya. Konflik versi meminta pembacaan ulang.
5. Audit mencatat aktor USER, bisnis atau tenant internal, objek, versi payload dan kebijakan, waktu, hasil, serta korelasi tanpa payload sensitif yang tidak diperlukan.
6. Sistem mencatat hasil eksekusi dan memverifikasi outcome dari sumber otoritatif sebelum menampilkan sukses.

## BR-APR-002

USER dapat menolak atau meminta revisi atas usulan yang belum layak. Usulan kembali ke status revisi dengan alasan dan versi sumber tanpa memicu eksekusi. Jika identitas USER tidak sesuai, akun tidak aktif, atau usulan kedaluwarsa, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
