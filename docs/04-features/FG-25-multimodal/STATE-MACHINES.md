# FG-25 · STATE-MACHINES

SM-MED-001 · Siklus interaksi multimodal

```mermaid
stateDiagram-v2
    [*] --> received
    received --> previewed: valid
    received --> received: isi berkas berbeda dari tipe deklarasi
    previewed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
