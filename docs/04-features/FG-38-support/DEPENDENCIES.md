# FG-38 · Dependensi

USER membuka tiket sendiri. ADMIN membalas melalui akses terbatas.

## Hard gate

FG-36

Dependensi di atas memblokir alur utama sampai kontrak dan bukti upstream tersedia. Bila hanya perlu receipt, snapshot atau referensi stabil, gunakan kontrak terbatas pada [CONTRACTS.md](CONTRACTS.md), bukan seluruh modul penyedia.

TASK `TASK-SUP-001` memakai branch rencana `feat/fg38-task-sup-001-support` yang belum dibuat. Bukti kosong berarti belum ada verifikasi runtime.
