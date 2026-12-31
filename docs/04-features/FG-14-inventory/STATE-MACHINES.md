# FG-14 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-INV-001 · Siklus interaksi inventory

```mermaid
stateDiagram-v2
    [*] --> available
    available --> reserved: valid
    available --> available: stok telah dicadangkan pesanan lain
    reserved --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.

SM-INV-002 · Pelepasan reservasi

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> released: reservation ID cocok, key baru, dan reservation belum consumed
    pending --> consumed: dipenuhi oleh transaksi
    consumed --> [*]
    released --> [*]
```

SM-INV-003 · Transfer antar lokasi

```mermaid
stateDiagram-v2
    [*] --> prepared
    prepared --> transferred: kedua mutasi commit atomik
    prepared --> rejected: saldo tidak cukup atau lokasi tidak aktif
```

SM-INV-004 · Rekonsiliasi fisik

```mermaid
stateDiagram-v2
    [*] --> counted
    counted --> adjusted: pemeriksaan versi lolos dan adjustment dicatat
    counted --> stale: saldo berubah setelah hitung
    stale --> counted: hitung ulang
```
