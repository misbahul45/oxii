# FG-28 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-MEM-001 · Siklus interaksi memory

```mermaid
stateDiagram-v2
    [*] --> candidate
    candidate --> confirmed: valid
    candidate --> candidate: bukti tidak lagi tersedia
    confirmed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
