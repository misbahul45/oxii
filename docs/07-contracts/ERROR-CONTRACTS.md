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
| 403 | role, status akun, kepemilikan, atau entitlement tidak mengizinkan | jangan retry tanpa perubahan otorisasi yang sah |
| 404 | resource tidak ditemukan atau disembunyikan dari akun | kembali ke daftar aman |
| 409 | versi/idempotency/resource state bertentangan | baca state terbaru sebelum membuat command baru |
| 422 | schema atau aturan domain menolak nilai | koreksi field |
| 429 | rate limit | patuhi `Retry-After` bila tersedia |
| 500 | bug tak terduga | sertakan request ID pada support; jangan kirim stack trace |
| 503 | dependensi sementara tidak siap | retry hanya bila request idempotent dan provider outcome diketahui |

| `error.code` | HTTP | Arti dan tindakan caller |
|---|---:|---|
| `AUTH_ADMIN_REQUIRED` | 403 | Endpoint hanya untuk ADMIN; jangan retry sebagai USER |
| `ACCOUNT_SUSPENDED` | 403 | Akun ditangguhkan; pending action juga berhenti |
| `BUSINESS_PROVISIONING_CONFLICT` | 409 | Satu USER sudah memiliki bisnis; baca hasil terbaru |
| `BUSINESS_OWNERSHIP_REQUIRED` | 403 | Akun tidak memiliki bisnis yang sah untuk operasi ini |
| `SUBSCRIPTION_INACTIVE` | 403 | Status langganan tidak mengizinkan operasi berbayar |
| `ENTITLEMENT_DISABLED` | 403 | Plan tidak mengaktifkan feature yang diminta |
| `USAGE_QUOTA_EXCEEDED` | 429 | Kuota habis; tampilkan reset dan pilihan plan |
| `PAYMENT_VERIFICATION_FAILED` | 422 | Callback tidak terverifikasi; subscription tidak berubah |
| `APPROVAL_EXPIRED` | 409 | Minta konfirmasi baru |
| `APPROVAL_PAYLOAD_CHANGED` | 409 | Version atau hash berubah; minta konfirmasi baru |
| `APPROVAL_REAUTH_REQUIRED` | 403 | Lakukan autentikasi ulang sebelum keputusan |
| `ADMIN_PRIVATE_DATA_DENIED` | 403 | Metadata ADMIN tidak mencakup konten privat pelanggan |
| `IDEMPOTENCY_CONFLICT` | 409 | Key sama dipakai untuk payload berbeda |

`error.code` stabil dan menjadi kontrak untuk UI. Bahasa pesan dapat berubah. Response error tidak menyatakan objek bisnis lain memang ada. Schema alur dan penyedia berada di [kontrak dua peran](TWO-ROLE-PROVIDER-SCHEMAS.md).

[Daftar bagian](README.md)
