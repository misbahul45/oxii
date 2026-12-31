# FG-38 · STATE-MACHINES

USER membuka tiket sendiri. ADMIN membalas melalui akses terbatas.

SM-SUP-001 · Siklus interaksi support

```mermaid
stateDiagram-v2
    [*] --> new
    new --> open: valid
    new --> new: lampiran mengandung rahasia
    open --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.

- SM-TKT-001 · requested → verified jika Hanya pembuka tiket dapat membaca balasan dan lampiran telah disaring. Jika gagal, tolak tanpa efek.
