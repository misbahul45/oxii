# FG-10 · Dependensi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Hard gate

FG-12, FG-13

Dependensi fitur utuh yang memblokir alur adalah pelanggan dan katalog. Stok cukup melalui kontrak receipt reservasi dari FG-14, bukan ketergantungan pada seluruh modul inventory. Receipt membawa reservation ID, order ID, product ID, quantity, result, dan version.

TASK `TASK-SAL-001` memakai branch rencana `feat/fg10-task-sal-001-sales` yang belum dibuat. Bukti kosong berarti belum ada verifikasi runtime.
