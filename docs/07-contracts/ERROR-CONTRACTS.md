# Kontrak error

```json
{
  "error": {
    "code": "inventory.insufficient_stock",
    "message": "Jumlah tersedia tidak mencukupi.",
    "fields": [],
    "retryable": false
  },
  "request_id": "uuid"
}
```

| HTTP | Kapan dipakai | Perilaku caller |
|---|---|---|
| 400 | request tidak dapat diparse | perbaiki format; jangan retry identik |
| 401 | sesi tidak ada/expired | login ulang; jangan menampilkan payload privat |
| 403 | actor tidak memiliki izin | jangan retry tanpa perubahan membership/permission |
| 404 | resource tidak ditemukan atau disembunyikan dari actor | kembali ke daftar aman |
| 409 | versi/idempotency/resource state bertentangan | baca state terbaru sebelum membuat command baru |
| 422 | schema atau aturan domain menolak nilai | koreksi field |
| 429 | rate limit | patuhi `Retry-After` bila tersedia |
| 500 | bug tak terduga | sertakan request ID pada support; jangan kirim stack trace |
| 503 | dependensi sementara tidak siap | retry hanya bila request idempotent dan provider outcome diketahui |

`error.code` stabil dan menjadi kontrak untuk UI. Bahasa pesan dapat berubah. Response error tidak menyatakan objek tenant lain memang ada.

[Daftar bagian](README.md)
