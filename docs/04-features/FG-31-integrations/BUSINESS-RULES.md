# FG-31 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-INT-001

Jika penyedia meminta izin tulis, hentikan proses pada `pending`. Jangan terbitkan `integrations.connected.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-INT-002

rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti. Jika sinkronisasi aktif belum berhenti dengan aman, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
