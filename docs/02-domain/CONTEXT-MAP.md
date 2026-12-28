# Peta konteks

```mermaid
flowchart LR
  IAM[Identity and Workspace] -->|tenant, membership| OPS[Sales and Operations]
  CAT[Catalog] -->|price and product facts| SAL[Sales]
  SAL -->|reserve and fulfill| INV[Inventory]
  PUR[Procurement] -->|receipt| INV
  SAL --> FIN[Finance]
  INV --> ANA[Analytics]
  FIN --> ANA
  KNO[Knowledge] --> AI[Agent orchestration]
  ANA --> AI
  AI --> PROP[Action proposal]
  PROP --> POL[Policy and approval]
  POL --> EXE[Execution]
  EXE --> OUT[Outcome evaluation]
  OUT --> ANA
```

Identity menerbitkan konteks tenant yang terverifikasi. Pemilik setiap service memeriksa konteks tersebut lagi pada operasi tulis. Event memberitahu perubahan yang sudah commit; event bukan pengganti transaksi sumber.

## Kontrak antar konteks

- Sales menyimpan snapshot harga dan meminta Inventory melakukan reservasi dalam transaksi yang memiliki batas yang ditentukan oleh implementasi.
- Procurement membentuk penerimaan; Inventory baru menambah jumlah fisik dari penerimaan yang valid.
- Analytics membaca transaksi yang sudah commit dan menyimpan definisi, periode, timezone, serta versi perhitungan.
- Agent menerima hasil terfilter dan sumber bukti. Agent tidak menerima akses bebas ke query atau provider.
- Governance mengikat approval pada `proposal_id`, versi, hash payload, pelaku, dan masa berlaku.
- Execution mengecek ulang izin dan keputusan sebelum mengubah data atau menghubungi provider.

[Daftar bagian](README.md)
