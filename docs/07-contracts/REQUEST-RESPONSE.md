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

Server membaca harga aktif dan menghitung total. Klien tidak mengirim nilai otoritatif untuk total. Tenant diambil dari actor context.

```json
{
  "data": { "id": "uuid", "status": "confirmed", "version": 1 },
  "request_id": "uuid"
}
```

Response mutasi menunjukkan hasil commit. Untuk job asynchronous, response menunjukkan `job_id` dan status penerimaan, bukan mengklaim task selesai.

## Validasi

Field invalid mengembalikan pointer field, stable `code`, dan pesan yang bisa dipahami. Jangan mengembalikan SQL, stack trace, secret, atau isi resource yang actor tidak boleh baca.

[Error contract](ERROR-CONTRACTS.md)

[Daftar bagian](README.md)
