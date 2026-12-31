# FG-36 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-SEC-001 · Siklus interaksi settings-security

```mermaid
stateDiagram-v2
    [*] --> granted
    granted --> revoked: valid
    granted --> granted: tujuan pemrosesan tidak dikenal
    revoked --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
