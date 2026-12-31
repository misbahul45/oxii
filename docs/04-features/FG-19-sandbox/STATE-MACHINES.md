# FG-19 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-SIM-001 · Siklus interaksi sandbox

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> simulated: valid
    draft --> draft: biaya dasar tidak diketahui
    simulated --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
