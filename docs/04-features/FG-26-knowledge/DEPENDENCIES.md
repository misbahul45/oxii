# FG-26 · Dependensi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Hard gate

FG-04

Dependensi di atas memblokir alur utama sampai kontrak dan bukti upstream tersedia. Bila hanya perlu receipt, snapshot atau referensi stabil, gunakan kontrak terbatas pada [CONTRACTS.md](CONTRACTS.md), bukan seluruh modul penyedia.

TASK `TASK-KNO-001` sedang dikerjakan pada branch lokal `feat/fg26-task-kno-001-knowledge`. Uji integrasi workspace FG-04 dan alur knowledge lokal lulus di Docker. FG-04 masih `IN_REVIEW`, sehingga kesiapan hard gate dan penerimaan PM belum diputuskan. Lihat [catatan eksekusi](../../11-engineering-loop/context/CURRENT-EXECUTION-STATE.md) untuk bukti dan batasnya.
