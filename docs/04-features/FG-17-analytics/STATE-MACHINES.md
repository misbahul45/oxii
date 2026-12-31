# FG-17 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-ANA-001 · Siklus interaksi analytics

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> computed: valid
    pending --> pending: zona waktu usaha belum ditetapkan
    computed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
