# Pagination

List endpoint mengembalikan `items`, `next_cursor`, dan `has_more`. `limit` memiliki default serta batas maksimum per endpoint. Cursor opaque membawa sort tuple, filter hash, tenant scope, dan versi format; client tidak membentuk cursor.

Urutkan secara deterministik dengan pasangan `created_at, id` atau sort yang didokumentasikan. Tolak cursor yang dipakai pada tenant, filter, atau resource berbeda. Cursor tidak memberi izin; setiap halaman menjalankan otorisasi lagi.

Cursor invalid/expired menghasilkan error stabil. Untuk data yang berubah, jelaskan bahwa pagination bukan snapshot konsisten kecuali contract endpoint secara khusus menjaminnya.

[Daftar bagian](README.md)
