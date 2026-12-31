# FG-31 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-INT-001 · Siklus interaksi integrations

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> connected: valid
    pending --> pending: penyedia meminta izin tulis
    connected --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
