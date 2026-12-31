# FG-33 · STATE-MACHINES

Pensiun. Simpan audit lama. Tutup undangan, keanggotaan dan pengalihan peran.

## Arsip sebelum migrasi dan referensi ID

SM-TEM-001 · Siklus interaksi team

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> invited: valid
    draft --> draft: penerima sudah menjadi anggota
    invited --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
