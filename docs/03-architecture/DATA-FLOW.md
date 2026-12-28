# Aliran data

1. Web mengirim request dengan sesi, CSRF protection untuk mutasi browser, request ID, dan payload yang tervalidasi.
2. API membentuk actor context dari kredensial. Service memeriksa tenant, role, status record, versi, dan policy.
3. Repository menjalankan query dengan tenant scope; database menjaga constraint dan transaksi.
4. API menyimpan perubahan, audit, dan event outbox dalam batas commit yang sesuai.
5. Worker yang di-dispatch memeriksa signature, idempotency, lease, dan ulangi validasi domain sebelum bekerja.
6. Web menerima response terstruktur. Hasil AI membawa provenance dan status ketidakpastian.

Jangan log token sesi, secret, dokumen mentah, prompt berisi data pelanggan, atau payload aksi penuh. Untuk diagnosis simpan ID korelasi, ID tenant internal yang aman, jenis operasi, dan ringkasan hasil yang disamarkan.

[Kontrak request](../07-contracts/REQUEST-RESPONSE.md) · [observability](../13-observability/README.md)

[Daftar bagian](README.md)
