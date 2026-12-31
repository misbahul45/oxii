# FG-22 · USER-FLOWS

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

UF-APR-001 · USER membuka `/approval` untuk meninjau usulan AI pada bisnis sendiri. Sistem menentukan bisnis dari sesi dan menampilkan kartu persetujuan berisi deskripsi tindakan, bukti, risiko, biaya, payload, versi payload, hash integritas, kebijakan, dan masa berlaku.

1. AI mengusulkan tindakan tanpa efek eksternal.
2. USER meninjau payload dan secara eksplisit mengonfirmasi atau menolaknya.
3. Sistem memvalidasi identitas USER, status akun, kepemilikan bisnis, entitlement, kebijakan, versi payload, dan integritas segera sebelum efek.
4. Risiko tinggi memerlukan autentikasi ulang dan ambang risiko finansial tetap berlaku.
5. Sistem mengeksekusi hanya konfirmasi yang berwenang, mencatat hasil, dan memverifikasi outcome.

USER lain dan ADMIN tidak dapat mengonfirmasi. Konfirmasi kedaluwarsa, payload berubah, tindakan canceled, atau akun suspended ditolak sebelum efek eksternal. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Perubahan payload memerlukan tinjauan dan konfirmasi baru. `Idempotency-Key` mencegah efek ganda.

## UF-APR-002 · menolak atau meminta revisi atas usulan yang belum layak

USER menggunakan `/approvals/revision` untuk menolak atau meminta revisi atas usulan yang belum layak. Hasil berhasil: **usulan kembali ke status revisi dengan alasan dan versi sumber tanpa eksekusi**. Jika identitas USER tidak sesuai, akun tidak aktif, atau usulan kedaluwarsa, operasi ditolak sebelum commit dan state sebelumnya tetap utuh. Request/correlation ID melacak percobaan. `Idempotency-Key` mencegah efek ganda.
