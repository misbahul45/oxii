# FG-32 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-SYN-001

Jika kolom SKU hilang, hentikan proses pada `uploaded`. Jangan terbitkan `import_sync.validated.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-SYN-002

baris valid diterapkan dan baris gagal tetap tersedia untuk diperbaiki. Jika pemetaan berubah setelah pratinjau atau ada konflik duplikat, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
