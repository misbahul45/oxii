# FG-27 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-KGR-001 · Siklus interaksi knowledge-graph

```mermaid
stateDiagram-v2
    [*] --> candidate
    candidate --> verified: valid
    candidate --> candidate: simpul tujuan sudah diarsipkan
    verified --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
