# FG-10 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-SAL-001 · Siklus interaksi sales

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> confirmed: valid
    draft --> draft: kuantitas diminta melebihi stok tersedia
    confirmed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.

SM-SAL-002 · Pembatalan pesanan

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> cancelled: dibatalkan sebelum konfirmasi
    confirmed --> cancelled: belum fulfilled, Sales meminta Inventory melepas reservation ID sekali
    confirmed --> confirmed: sudah fulfilled atau lease/versi berubah
    fulfilled --> [*]
    cancelled --> [*]
```

SM-SAL-003 · Pembayaran pesanan

```mermaid
stateDiagram-v2
    [*] --> unpaid
    unpaid --> partially_paid: pembayaran valid kurang dari saldo
    unpaid --> paid: pembayaran valid melunasi saldo
    partially_paid --> paid: pembayaran berikutnya melunasi saldo
    paid --> refunded: refund yang disetujui tidak melebihi pembayaran tertangkap
```

SM-SAL-004 · Retur dan refund

```mermaid
stateDiagram-v2
    [*] --> fulfilled
    fulfilled --> return_requested: barang dan alasan tercatat
    return_requested --> returned: penerimaan retur diverifikasi
    returned --> refunded: refund tidak melebihi pembayaran tertangkap
    return_requested --> rejected: bukti tidak memenuhi kebijakan
```

SM-SAL-005 · Pemenuhan

```mermaid
stateDiagram-v2
    [*] --> confirmed
    confirmed --> fulfilling: syarat pembayaran terpenuhi
    fulfilling --> fulfilled: bukti pemenuhan tersimpan
    fulfilling --> failed: kegagalan tercatat
    failed --> fulfilling: retry aman tanpa duplikasi
```
