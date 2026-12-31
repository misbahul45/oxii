# FG-19 · DATA-MODEL

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Sumber logis `simulation_scenarios`. Periksa status fisiknya di [cakupan tabel](../../06-database/TABLE-COVERAGE.md) sebelum menulis migrasi. Periksa versi simulation_scenarios dan izin dalam batas operasi yang sama. Catat hasil dan bukti audit sebelum mengirim sinyal. Kegagalan membatalkan seluruh perubahan.
