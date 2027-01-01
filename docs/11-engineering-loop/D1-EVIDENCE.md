# D1 · Bukti integrasi lokal

Status `IN_REVIEW` untuk 21 tugas aktif di `feat/d1-business-flows`. Penugasan dan batas bisnis mengikuti [alokasi](../10-project-management/MASTER-TASK-ALLOCATION.md) dan [arsitektur dua peran](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md). Tugas TEM tetap dipensiunkan.

| Kelompok | Tugas | Perilaku yang diperiksa |
|---|---|---|
| FG-02 | TASK-AUT-001, TASK-AUT-002, TASK-AUT-003, TASK-AUT-004, TASK-AUT-005, TASK-AUT-006, TASK-IDN-001, TASK-SES-001 | Registrasi USER, verifikasi, reset sandi, sesi dan penonaktifan. ADMIN diprovisikan secara internal. Logout menghapus kuki lokal dan meminta pencabutan sesi server. Saat API gagal, sesi server dapat tetap berlaku. |
| FG-03 | TASK-ONB-001, TASK-ONB-002 | Draf manual dan konfirmasi memperbarui profil tunggal dengan pemeriksaan versi. Pembacaan kembali menggunakan bisnis dari sesi. |
| FG-04 | TASK-BIZ-001, TASK-PRF-001, TASK-ISO-001 | Kepemilikan tunggal, isolasi tenant, profil Bisnis Saya dan pengalihan rute ganti bisnis. |
| FG-22 | TASK-APR-001, TASK-APR-002 | Persetujuan, penolakan beralasan dan revisi. Versi serta hash mengikat keputusan. Risiko tinggi memerlukan autentikasi ulang sekali pakai. Pengusul tidak dapat memberikan persetujuan sendiri. |
| FG-34 | TASK-POL-001, TASK-POL-002 | Batas pengeluaran dan aktivasi revisi. Aktivasi ulang versi lama tidak menyebabkan pemakaian ulang nomor versi baru. |
| FG-35 | TASK-NTF-001, TASK-NTF-002 | Pemberitahuan dalam aplikasi, pembacaan idempoten dan preferensi kategori per pengguna. |
| FG-36 | TASK-SEC-001, TASK-SEC-002 | Pencabutan, penegakan dan pemulihan izin. Pemilik terverifikasi diizinkan. ADMIN dan kepemilikan yang dikarantina ditolak. |

## Pemeriksaan

`bun run check:ci` lulus di Docker. Setelah perbaikan interaksi keputusan, `bun run format:check` dan `bun run check` juga lulus. Hasil akhir mencakup 781 uji unit API, 456 uji web, 205 uji integrasi API, pemeriksaan tipe, sinkronisasi kontrak, build produksi dan smoke test login, penyelesaian job serta event. Dua peringatan navigasi lama tersisa di `dashboard-page.tsx` dan `bff-client.ts`. Tidak ada error lint.

- Docker Compose pengembangan dengan PostgreSQL dan Redis lokal. Daftar pengujian tiap tugas ada di [registri](../registry/implementation-tasks.json). Kontrak FastAPI dan klien dihasilkan ulang untuk 95 path.
- Playwright dengan USER uji terverifikasi menjalankan 23 kasus pada account-security, authentication, settings-security, workspace dan typography. Seluruhnya lulus. Sebagian alur registrasi dan reset memakai respons terkendali.
- Playwright dengan akun demo menjalankan 15 kasus development dan pm-execution. Seluruhnya lulus. Dua kasus eksekusi mencegat BFF dan tidak mengubah harga sungguhan.
- Pemeriksaan tambahan melalui Chromium pada lebar 390 dan 1440 piksel mencakup login, onboarding, profil, kebijakan, keputusan dan notifikasi. Draf, konfirmasi dan perubahan batas diuji melalui aplikasi lokal.
- Pada lebar 390 piksel, tiga usulan independen disiapkan langsung di basis data QA lokal. Browser menolak satu usulan, meminta revisi atas usulan kedua dan menyetujui usulan ketiga melalui autentikasi ulang. BFF dan API asli menyimpan keputusan. Pembacaan ulang menampilkan kedua alasan dan status persetujuan tanpa mengeksekusi perubahan harga. Uji ini menemukan bahwa tombol perlu menunggu pemuatan ulang daftar sebelum menerima tindakan berikutnya.

## Batas penerimaan

Figma OXII menjadi acuan visual untuk tipografi, komposisi, gambar dan tombol. Logo memakai aset publik yang sama dengan halaman utama. Peran, izin, status, rute, dan data mengikuti spesifikasi fitur. Tidak ada login sosial atau data bisnis contoh yang ditambahkan ke produksi.

Lingkungan lokal menggunakan penyedia AI uji. Pembuatan usulan independen oleh AI produksi, pengiriman surel eksternal, uji beban K6, migrasi data pelanggan dan deployment tidak diuji dalam pekerjaan D1 ini. API-IDN-001 dan API-SES-001 tetap berupa usulan rute. Aturan identitas dan sesi diterapkan melalui autentikasi serta provisioning internal.
