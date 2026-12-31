# FG-08 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-MKT-001 · Siklus interaksi market-intelligence

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> recorded: valid
    draft --> draft: sumber tidak diberikan
    recorded --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
