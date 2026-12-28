@FG-02
Feature: mendaftarkan email dan sandi

  @BDD-AUT-001 @UF-AUT-001 @positive @e2e @R1 @P0
  Scenario: mendaftarkan email dan sandi
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mendaftarkan email dan sandi
    Then akun menunggu verifikasi email

  @BDD-AUT-002 @UF-AUT-001 @negative @boundary @R1 @P0
  Scenario: email sudah terdaftar
    Given pemilik mencoba mendaftarkan email dan sandi
    And email sudah terdaftar
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-AUT-003 @UF-AUT-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given email sudah terdaftar
    When pemilik mencoba mendaftar lagi
    Then sistem tidak mengungkap data akun dan tidak membuat akun kedua

  @BDD-AUT-004 @UF-AUT-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mendaftarkan email dan sandi diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-AUT-005 @UF-AUT-002 @positive @R1 @P0
  Scenario: meminta reset kata sandi
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik meminta reset kata sandi
    Then tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar

  @BDD-AUT-006 @UF-AUT-002 @negative @boundary @recovery @R1 @P0
  Scenario: alamat belum terverifikasi atau batas permintaan tercapai
    Given pemilik mencoba meminta reset kata sandi
    And alamat belum terverifikasi atau batas permintaan tercapai
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-AUT-007 @UF-AUT-003 @positive @R1 @P0
  Scenario: memverifikasi alamat email
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik memverifikasi alamat email
    Then akun aktif setelah token sekali pakai yang cocok digunakan

  @BDD-AUT-008 @UF-AUT-003 @negative @boundary @recovery @R1 @P0
  Scenario: token kedaluwarsa, sudah dipakai, atau tidak cocok
    Given pemilik mencoba memverifikasi alamat email
    And token kedaluwarsa, sudah dipakai, atau tidak cocok
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-AUT-009 @UF-AUT-004 @positive @R1 @P0
  Scenario: mengakhiri sesi akun
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mengakhiri sesi akun
    Then sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak

  @BDD-AUT-010 @UF-AUT-004 @negative @boundary @recovery @R1 @P0
  Scenario: sesi sudah dicabut atau bukan milik aktor
    Given pemilik mencoba mengakhiri sesi akun
    And sesi sudah dicabut atau bukan milik aktor
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-AUT-011 @UF-AUT-005 @positive @R1 @P0
  Scenario: menonaktifkan akun secara aman
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menonaktifkan akun secara aman
    Then akun tidak dapat masuk dan tindakan serta masa retensi dicatat

  @BDD-AUT-012 @UF-AUT-005 @negative @boundary @recovery @R1 @P0
  Scenario: akun masih menjadi pemilik tunggal workspace aktif
    Given pemilik mencoba menonaktifkan akun secara aman
    And akun masih menjadi pemilik tunggal workspace aktif
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-AUT-013 @UF-AUT-006 @positive @e2e @R1 @P0
  Scenario: masuk dengan kredensial akun aktif
    Given pemilik memiliki kredensial valid untuk akun dan tenant aktif
    When pemilik masuk dengan email dan sandi
    Then sesi web aktif untuk pengguna dan tenant yang sama dan audit login tercatat

  @BDD-AUT-014 @UF-AUT-006 @negative @boundary @R1 @P0
  Scenario: kredensial salah
    Given pemilik memakai email atau sandi yang salah
    When pemilik masuk dengan email dan sandi
    Then tidak ada sesi baru dan respons tidak mengungkap apakah akun terdaftar

  @BDD-AUT-015 @UF-AUT-006 @negative @authorization @R1 @P0
  Scenario: tenant tidak aktif
    Given pemilik memiliki kredensial benar tetapi tenant tidak aktif
    When pemilik masuk dengan email dan sandi
    Then tenant tidak aktif menghasilkan respons generik tanpa sesi
