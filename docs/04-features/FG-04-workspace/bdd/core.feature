@FG-04
Feature: memilih ruang kerja berdasarkan slug

  @BDD-WSP-001 @UF-WSP-001 @positive @e2e @R1 @P0
  Scenario: memilih ruang kerja berdasarkan slug
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik memilih ruang kerja berdasarkan slug
    Then hanya data ruang kerja terpilih yang tampil

  @BDD-WSP-002 @UF-WSP-001 @negative @boundary @R1 @P0
  Scenario: keanggotaan dicabut
    Given pemilik mencoba memilih ruang kerja berdasarkan slug
    And keanggotaan dicabut
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-WSP-003 @UF-WSP-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik memilih ruang kerja berdasarkan slug
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-WSP-004 @UF-WSP-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi memilih ruang kerja berdasarkan slug diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-WSP-005 @UF-WSP-002 @positive @R1 @P0
  Scenario: berpindah ruang kerja aktif
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik berpindah ruang kerja aktif
    Then pembacaan berikutnya memakai ruang kerja yang dipilih

  @BDD-WSP-006 @UF-WSP-002 @negative @boundary @recovery @R1 @P0
  Scenario: slug tidak dikenal atau keanggotaan telah dicabut
    Given pemilik mencoba berpindah ruang kerja aktif
    And slug tidak dikenal atau keanggotaan telah dicabut
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
