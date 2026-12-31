# FG-06 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-COP-001

Jika dokumen rujukan sudah dicabut, hentikan proses pada `asked`. Jangan terbitkan `copilot.answered.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-COP-002

jawaban menyertakan rujukan sumber berwenang dan batas kepastian. Jika sumber tidak tersedia atau bertentangan, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.

- BR-CTX-001 · Tolak ADMIN, akun nonaktif, bisnis asing, hak AI kosong dan kuota habis sebelum memanggil model

- BR-EVL-001 · Uji isolasi dua akun, batas iterasi, abstensi tanpa sumber dan pencegahan eksekusi mandiri
