# FG-26 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-KNO-001 · Siklus interaksi knowledge

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> published: valid
    draft --> draft: dokumen sumber kosong
    published --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
