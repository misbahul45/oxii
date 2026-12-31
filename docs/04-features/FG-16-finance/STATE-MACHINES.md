# FG-16 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-FIN-001 · Siklus interaksi finance

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> posted: valid
    draft --> draft: referensi transaksi telah dibukukan
    posted --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
