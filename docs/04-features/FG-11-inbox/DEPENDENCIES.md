# FG-11 · Dependensi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Hard gate

FG-12

Dependensi di atas memblokir alur utama sampai kontrak dan bukti upstream tersedia. Bila hanya perlu receipt, snapshot atau referensi stabil, gunakan kontrak terbatas pada [CONTRACTS.md](CONTRACTS.md), bukan seluruh modul penyedia.

TASK `TASK-INB-001` memakai branch rencana `feat/fg11-task-inb-001-inbox` yang belum dibuat. Bukti kosong berarti belum ada verifikasi runtime.
