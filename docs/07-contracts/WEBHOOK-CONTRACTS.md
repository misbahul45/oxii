# Kontrak webhook

Receiver memvalidasi signature pada raw body sebelum parse, timestamp tolerance, provider delivery ID, dan content size. Signature invalid ditolak tanpa enqueue. Simpan receipt/dedupe key sebelum mengakui penerimaan agar retry provider idempotent.

Response 2xx berarti callback tersimpan, bukan selalu berarti pekerjaan selesai. Error sementara dapat meminta retry sesuai provider contract; error terminal atau signature invalid tidak meminta retry otomatis. Log hanya safe metadata, provider, delivery ID yang disamarkan, status, dan request ID.

Callback payment SaaS mengikuti `VerifiedPaymentEvent` pada [skema D3](TWO-ROLE-PROVIDER-SCHEMAS.md). Backend memeriksa nominal, mata uang, subscription reference, dan `(provider, delivery_id)` sebelum mengubah subscription. Callback duplikat atau terlambat tidak boleh menggandakan efek. Pembayaran SaaS terpisah dari pembayaran penjualan bisnis.

Webhook outbound pada masa depan memerlukan signature, timestamp, replay tolerance, retry schedule, delivery ID, endpoint allow-list/SSRF control, dan pengelolaan kegagalan penerima.

[Daftar bagian](README.md)
