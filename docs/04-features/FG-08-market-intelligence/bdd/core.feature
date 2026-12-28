@FG-08
Feature: mencatat harga pesaing beserta sumber

  @BDD-MKT-001 @UF-MKT-001 @positive @e2e @R1 @P0
  Scenario: mencatat harga pesaing beserta sumber
    Given analis memiliki izin dan prasyarat yang valid
    When analis mencatat harga pesaing beserta sumber
    Then observasi menampilkan tanggal dan asal harga

  @BDD-MKT-002 @UF-MKT-001 @negative @boundary @R1 @P0
  Scenario: sumber tidak diberikan
    Given analis mencoba mencatat harga pesaing beserta sumber
    And sumber tidak diberikan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-MKT-003 @UF-MKT-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given analis tidak berwenang untuk objek atau tenant yang diminta
    When analis mencatat harga pesaing beserta sumber
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-MKT-004 @UF-MKT-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mencatat harga pesaing beserta sumber diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-MKT-005 @UF-MKT-002 @positive @R1 @P0
  Scenario: membandingkan observasi harga pesaing
    Given analis memiliki izin dan prasyarat yang valid
    When analis membandingkan observasi harga pesaing
    Then perbandingan menunjukkan produk, harga, sumber, dan waktu observasi

  @BDD-MKT-006 @UF-MKT-002 @negative @boundary @recovery @R1 @P0
  Scenario: produk pembanding atau sumber tidak dapat diverifikasi
    Given analis mencoba membandingkan observasi harga pesaing
    And produk pembanding atau sumber tidak dapat diverifikasi
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
