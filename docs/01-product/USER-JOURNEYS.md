# Perjalanan pengguna

Model aktif mengikuti [ADR-008](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md). USER terautentikasi mengelola satu bisnis. Sistem menentukan bisnis dari sesi dan data server-side. ADMIN mengelola platform secara terpisah.

## Dari pendaftaran ke Command Center

Pengunjung membaca tujuan produk, mendaftar sebagai USER, memverifikasi email, lalu masuk. Sistem memprovisikan satu bisnis dan menjalankan onboarding profil usaha. Setelah provisioning, USER membuka Command Center tanpa memilih workspace atau bisnis. Sistem tidak menganggap akun terverifikasi sebelum verifikasi berhasil.

## Dari produk ke laporan omzet

USER mendaftarkan produk dan stok awal untuk bisnis sendiri. USER memilih atau membuat pelanggan, membuat pesanan, lalu mengonfirmasikannya. Konfirmasi memeriksa stok dan menyimpan harga saat transaksi. Pemenuhan memperbarui stok menurut aturan inventory. Laporan omzet memasukkan hanya status order yang ditentukan pada kontrak metric.

## Dari usulan AI ke hasil yang terukur

AI mengusulkan tindakan untuk bisnis USER. USER meninjau kartu persetujuan yang memuat deskripsi tindakan, bukti, asumsi, biaya, risiko, payload, versi payload, dan masa berlaku. USER secara eksplisit mengonfirmasi atau menolak usulan tersebut.

Sistem memvalidasi identitas USER, kepemilikan bisnis, status akun, kebijakan, integritas payload, dan otorisasi segera sebelum eksekusi. Risiko tinggi memerlukan autentikasi ulang. Sistem hanya mengeksekusi tindakan yang berwenang, mencatat hasil, lalu memverifikasi outcome terhadap sumber otoritatif.

## Saat data belum cukup

OXII menampilkan data yang tersedia dan bagian yang hilang. USER dapat memperbaiki data atau menunda tindakan. AI harus menyebut ketidakpastian dan abstain jika sumber tidak cukup.

## Alur ADMIN platform

ADMIN mengelola akun terdaftar, status akun pelanggan, langganan, plan, pembayaran platform, tiket dukungan, konfigurasi, dan audit administratif. ADMIN tidak otomatis mengakses konten bisnis privat. ADMIN tidak dapat mengonfirmasi atau mengeksekusi tindakan bisnis USER melalui hak platform.

Alur silang terkait tersedia di [WF-001 sampai WF-015](../05-userflows/CROSS-MODULE-FLOWS.md).

[Daftar bagian](README.md)
