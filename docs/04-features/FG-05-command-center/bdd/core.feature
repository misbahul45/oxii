@FG-05
Feature: memilih periode ringkasan penjualan

  @BDD-CMD-001 @UF-CMD-001 @positive @e2e @R1 @P0
  Scenario: memilih periode ringkasan penjualan
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik memilih periode ringkasan penjualan
    Then kartu omzet menyertakan periode dan sumber

  @BDD-CMD-002 @UF-CMD-001 @negative @boundary @R1 @P0
  Scenario: periode terbalik
    Given pemilik mencoba memilih periode ringkasan penjualan
    And periode terbalik
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-CMD-003 @UF-CMD-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik memilih periode ringkasan penjualan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-CMD-004 @UF-CMD-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi memilih periode ringkasan penjualan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-CMD-005 @UF-CMD-002 @positive @R1 @P0
  Scenario: menyimpan periode ringkasan pilihan
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menyimpan periode ringkasan pilihan
    Then ringkasan menampilkan periode, zona waktu, dan sumber metrik yang dipilih

  @BDD-CMD-006 @UF-CMD-002 @negative @boundary @recovery @R1 @P0
  Scenario: rentang tanggal terbalik atau sumber data belum lengkap
    Given pemilik mencoba menyimpan periode ringkasan pilihan
    And rentang tanggal terbalik atau sumber data belum lengkap
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
