# Logging

Log memakai event terstruktur dengan `timestamp`, `severity`, `service`, `environment`, `event_name`, `request_id`, dan `correlation_id`. Tambahkan `tenant_ref` internal hanya jika aman dan dibutuhkan untuk diagnosis. Jangan memakai label high-cardinality seperti user ID atau request ID sebagai metric label.

Log sukses dan penolakan auth mencatat outcome, kode alasan, latency, serta objek yang dirujuk bila aman. Jangan simpan token, password, secret, full prompt, isi dokumen, URL yang memuat kredensial, atau payload customer mentah.

Redaksi dilakukan sebelum log exporter. Uji redaction lewat test fixture dan pastikan error handler tidak membocorkan detail internal ke client.

[Daftar bagian](README.md)
