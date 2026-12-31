# FG-01 · STATE-MACHINES

Pengunjung melihat harga per bisnis. Pendaftaran selalu menghasilkan USER.

SM-PUB-001 · Siklus interaksi public-discovery

```mermaid
stateDiagram-v2
    [*] --> public
    public --> published: valid
    public --> public: tautan tujuan tidak tersedia
    published --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
