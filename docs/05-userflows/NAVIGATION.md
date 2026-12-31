# Navigasi

[Alur pengguna dua peran](TWO-ROLE-USER-FLOWS.md) adalah acuan kanonik untuk navigasi target.

`USER` masuk langsung ke Command Center atau onboarding untuk satu bisnis yang diresolusikan server. `ADMIN` masuk ke `/admin`. Pengunjung hanya melihat halaman publik dan authentication.

| Area | Entry point | Pembatasan |
|---|---|---|
| USER | `/command-center`, `/copilot`, `/business`, `/billing` | Hanya bisnis milik akun yang terautentikasi |
| Modul bisnis USER | `/catalog`, `/customers`, `/sales`, `/inventory`, `/procurement`, `/finance` | Entitlement dan kuota tetap berlaku |
| AI USER | `/knowledge`, `/memory`, `/approval`, `/outcome` | Konteks bisnis dan approval divalidasi server |
| ADMIN | `/admin`, `/admin/users`, `/admin/subscriptions`, `/admin/usage` | Metadata dan operasi platform saja |

Workspace switcher, pemilihan slug, undangan tim, membership, dan penetapan peran bisnis tidak boleh tampil pada produk aktif. Route guard membantu UX dan tidak menggantikan otorisasi API.

Gunakan `returnTo` internal yang tervalidasi. Jangan mempertahankan query berisi secret atau identifier bisnis yang belum diotorisasi.

[Route registry historis](ROUTE-REGISTRY.md)

[Daftar bagian](README.md)
