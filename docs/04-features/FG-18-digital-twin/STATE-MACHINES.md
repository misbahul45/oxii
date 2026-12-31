# FG-18 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-TWN-001 · Siklus interaksi digital-twin

```mermaid
stateDiagram-v2
    [*] --> collecting
    collecting --> frozen: valid
    collecting --> collecting: metrik berasal dari periode berbeda
    frozen --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
