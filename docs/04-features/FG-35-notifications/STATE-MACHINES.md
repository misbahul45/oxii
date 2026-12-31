# FG-35 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-NTF-001 · Siklus interaksi notifications

```mermaid
stateDiagram-v2
    [*] --> unread
    unread --> read: valid
    unread --> unread: pemberitahuan milik akun lain
    read --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
