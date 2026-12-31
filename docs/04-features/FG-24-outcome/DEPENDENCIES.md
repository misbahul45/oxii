# FG-24 · Dependensi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Hard gate

FG-23

Eksekusi FG-23 adalah hard gate. FG-17 hanya dibutuhkan sebagai kontrak metric snapshot berisi metric ID, tenant, periode, nilai, dan versi sumber; tidak membutuhkan seluruh modul analytics.

TASK `TASK-OUT-001` memakai branch rencana `feat/fg24-task-out-001-outcome` yang belum dibuat. Bukti kosong berarti belum ada verifikasi runtime.
