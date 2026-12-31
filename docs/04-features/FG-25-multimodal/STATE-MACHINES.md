# FG-25 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-MED-001 · Siklus interaksi multimodal

```mermaid
stateDiagram-v2
    [*] --> received
    received --> previewed: valid
    received --> received: isi berkas berbeda dari tipe deklarasi
    previewed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
