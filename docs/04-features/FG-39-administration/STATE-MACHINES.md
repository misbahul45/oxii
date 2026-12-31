# FG-39 · STATE-MACHINES

ADMIN mengelola platform dengan audit. Isi bisnis memerlukan akses dukungan terbatas.

SM-ADM-001 · Siklus interaksi administration

```mermaid
stateDiagram-v2
    [*] --> requested
    requested --> reviewed: valid
    requested --> requested: persetujuan pemilik tidak ada
    reviewed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.

- SM-ACC-001 · requested → verified jika Suspensi mencabut sesi dan pemulihan tercatat tanpa akses isi bisnis. Jika gagal, tolak tanpa efek.

- SM-ADJ-001 · requested → verified jika Perubahan menyimpan alasan, nilai sebelum dan sesudah serta pelaku. Jika gagal, tolak tanpa efek.
