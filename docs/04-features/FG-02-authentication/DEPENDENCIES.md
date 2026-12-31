# FG-02 · Dependensi

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

## Hard gate

Tidak ada prasyarat fitur bisnis.

Dependensi di atas memblokir alur utama sampai kontrak dan bukti upstream tersedia. Bila hanya perlu receipt, snapshot atau referensi stabil, gunakan kontrak terbatas pada [CONTRACTS.md](CONTRACTS.md), bukan seluruh modul penyedia.

TASK `TASK-AUT-001` memakai branch `feat/fg02-task-aut-001-authentication`. Branch itu sudah ada dan memuat implementasi siklus autentikasi yang belum di-commit. Bukti E2E dan tes mocked tercatat pada [TEST-PLAN.md](TEST-PLAN.md); bukti kosong pada bagian lain berarti verifikasi runtime untuk bagian itu belum ada.
