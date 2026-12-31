# FG-04 · STATE-MACHINES

Bisnis Saya. D1 menentukan bisnis dari sesi. WSP-001 dan WSP-002 hanya arsip.

- SM-BIZ-001 · requested → verified jika Dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak. Jika gagal, tolak tanpa efek.
- SM-PRF-001 · requested → verified jika Profil tersimpan tanpa pemilih slug, undangan dan rute ganti bisnis ditutup. Jika gagal, tolak tanpa efek.
- SM-ISO-001 · requested → verified jika Konflik multi-bisnis masuk karantina, transaksi lama utuh dan RLS menolak akun kedua. Jika gagal, tolak tanpa efek.

## Arsip sebelum migrasi dan referensi ID

SM-WSP-001 · Siklus interaksi workspace

```mermaid
stateDiagram-v2
    [*] --> unselected
    unselected --> active: valid
    unselected --> unselected: keanggotaan dicabut
    active --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
