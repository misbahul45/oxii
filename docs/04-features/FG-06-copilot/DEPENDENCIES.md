# FG-06 · Dependensi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Hard gate

FG-26

Dependensi di atas memblokir alur utama sampai kontrak dan bukti upstream tersedia. Bila hanya perlu receipt, snapshot atau referensi stabil, gunakan kontrak terbatas pada [CONTRACTS.md](CONTRACTS.md), bukan seluruh modul penyedia.

TASK `TASK-COP-001` memakai branch rencana `feat/fg06-task-cop-001-copilot` yang belum dibuat. Bukti kosong berarti belum ada verifikasi runtime.
