# Bentuk request dan response

## Mutasi

```http
POST /api/v1/orders
Idempotency-Key: 8ad61b7c-...
Content-Type: application/json
```

```json
{
  "customer_id": "uuid",
  "lines": [{ "product_id": "uuid", "quantity": "2.000" }],
  "expected_catalog_version": 3
}
```

Server membaca harga aktif dan menghitung total. Klien tidak mengirim nilai otoritatif untuk total. Konteks bisnis diambil dari akun terautentikasi dan kepemilikan yang diverifikasi server.

```json
{
  "data": { "id": "uuid", "status": "confirmed", "version": 1 },
  "request_id": "uuid"
}
```

Response mutasi menunjukkan hasil commit. Untuk job asynchronous, response menunjukkan `job_id` dan status penerimaan, bukan mengklaim task selesai.

Kontrak yang membutuhkan identitas memakai `AccountContext`, `BusinessProfile`, dan `AgentExecutionContext` dari [skema penyedia dua peran](TWO-ROLE-PROVIDER-SCHEMAS.md). Role hanya `ADMIN` atau `USER`. `business_id` pada response adalah hasil resolusi server, bukan selector yang dipercaya dari request.

## Validasi

Field invalid mengembalikan pointer field, stable `code`, dan pesan yang bisa dipahami. Jangan mengembalikan SQL, stack trace, secret, atau isi resource yang actor tidak boleh baca.

[Error contract](ERROR-CONTRACTS.md)

[Daftar bagian](README.md)
