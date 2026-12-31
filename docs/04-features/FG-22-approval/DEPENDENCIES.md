# FG-22 · Dependensi

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

## Hard gate

FG-21, FG-34

Dependensi di atas memblokir alur utama sampai kontrak dan bukti upstream tersedia. Bila hanya perlu receipt, snapshot atau referensi stabil, gunakan kontrak terbatas pada [CONTRACTS.md](CONTRACTS.md), bukan seluruh modul penyedia.

TASK `TASK-APR-001` memakai branch rencana `feat/fg22-task-apr-001-approval` yang belum dibuat. Bukti kosong berarti belum ada verifikasi runtime.
