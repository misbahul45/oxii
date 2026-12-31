# Konvensi API

HTTP adalah boundary publik antara web dan API yang dirilis terpisah. Contract source adalah schema FastAPI/OpenAPI. `packages/api-client` dihasilkan, bukan diedit manual.

- Resource privat memakai prefix `/api/v1`, session tervalidasi, `AccountRole`, dan status akun.
- Gunakan plural noun untuk collection dan singular ID path untuk resource.
- Mutasi menerima schema typed, validasi batas nilai, serta `Idempotency-Key` jika retry dapat menggandakan efek.
- Update yang bergantung versi menerima `expected_version`/`If-Match`; konflik mengembalikan versi saat ini yang aman dibuka.
- Server menyelesaikan satu bisnis dari akun terautentikasi. `tenant_id`, `workspace_id`, `business_id`, slug, dan header dari klien bukan bukti otorisasi.
- Registrasi publik selalu membuat `USER` dan tidak menerima pemilihan role. Endpoint ADMIN memerlukan `role = ADMIN` di server.
- Endpoint workspace, undangan, membership, dan penetapan peran bisnis yang retired tidak boleh memberi permissions lama.
- API mengembalikan timestamp UTC dalam format ISO 8601, enum string stabil, dan angka uang tanpa floating-point.
- Jangan membuat kontrak eksternal dari path usulan registry sebelum schema OpenAPI disetujui.

Schema D1, D3, dan PM AI berada di [skema penyedia dua peran](TWO-ROLE-PROVIDER-SCHEMAS.md). Status path historis tercatat pada [API registry](API-REGISTRY.md). Jalankan generate lalu verify ketika OpenAPI berubah.

[Daftar bagian](README.md)
