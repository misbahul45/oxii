# Konvensi API

HTTP adalah boundary publik antara web dan API yang dirilis terpisah. Contract source adalah schema FastAPI/OpenAPI. `packages/api-client` dihasilkan, bukan diedit manual.

- Resource privat memakai prefix `/api/v1` dan actor/session tervalidasi.
- Gunakan plural noun untuk collection dan singular ID path untuk resource.
- Mutasi menerima schema typed, validasi batas nilai, serta `Idempotency-Key` jika retry dapat menggandakan efek.
- Update yang bergantung versi menerima `expected_version`/`If-Match`; konflik mengembalikan versi saat ini yang aman dibuka.
- Jangan terima tenant sebagai authority dari body. Body tenant ID hanya boleh menjadi selector yang dicocokkan terhadap membership.
- API mengembalikan timestamp UTC dalam format ISO 8601, enum string stabil, dan angka uang tanpa floating-point.
- Jangan membuat kontrak eksternal dari path usulan registry sebelum schema OpenAPI disetujui.

Status path tercatat pada [API registry](API-REGISTRY.md). Jalankan generate lalu verify ketika OpenAPI berubah.

[Daftar bagian](README.md)
