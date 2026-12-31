# FG-29 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-PER-001 · Siklus interaksi personalization

```mermaid
stateDiagram-v2
    [*] --> default
    default --> customized: valid
    default --> default: kartu tidak diizinkan
    customized --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
