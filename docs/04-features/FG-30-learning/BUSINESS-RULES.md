# FG-30 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-LRN-001

Jika evaluasi belum lengkap, hentikan proses pada `draft`. Jangan terbitkan `learning.proposed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-LRN-002

hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan. Jika bukti tidak cukup atau perubahan kebijakan belum disetujui, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
