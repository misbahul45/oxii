# Navigasi

Navigasi menampilkan capability yang bisa digunakan actor pada workspace aktif. Rute privat menggunakan route guard dan API tetap melakukan otorisasi. Hide menu hanya membantu UX, bukan kontrol akses.

| Area | Entry point | Tujuan pengguna |
|---|---|---|
| Public | `/` | membaca produk dan menuju pendaftaran |
| Identity | `/authentication`, `/onboarding` | masuk, verifikasi, isi profil |
| Workspace | `/workspace` | memilih tenant yang masih diizinkan |
| Operasi | `/catalog`, `/customers`, `/sales`, `/inventory`, `/procurement`, `/finance` | mencatat dan memeriksa transaksi |
| Insight | `/command-center`, `/analytics`, `/digital-twin`, `/sandbox` | melihat keadaan dan membandingkan scenario |
| AI dan knowledge | `/copilot`, `/knowledge`, `/action-center` | bertanya, meninjau bukti, mengajukan proposal |
| Governance | `/approval`, `/execution`, `/team`, `/automation-policy`, `/settings-security` | mengatur izin dan meninjau tindakan |

Gunakan `returnTo` internal yang tervalidasi. Setelah sesi habis, simpan hanya tujuan internal aman dan ulangi navigasi setelah autentikasi. Jangan mempertahankan query berisi secret atau object ID tenant yang belum diotorisasi.

[Route registry](ROUTE-REGISTRY.md)

[Daftar bagian](README.md)
