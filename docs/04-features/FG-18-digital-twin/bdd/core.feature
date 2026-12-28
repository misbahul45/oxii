@FG-18
Feature: membekukan kondisi bisnis per tanggal

  @BDD-TWN-001 @UF-TWN-001 @positive @e2e @R1 @P0
  Scenario: membekukan kondisi bisnis per tanggal
    Given analis memiliki izin dan prasyarat yang valid
    When analis membekukan kondisi bisnis per tanggal
    Then snapshot mencatat versi metrik dan waktu potong

  @BDD-TWN-002 @UF-TWN-001 @negative @boundary @R1 @P0
  Scenario: metrik berasal dari periode berbeda
    Given analis mencoba membekukan kondisi bisnis per tanggal
    And metrik berasal dari periode berbeda
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-TWN-003 @UF-TWN-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given analis tidak berwenang untuk objek atau tenant yang diminta
    When analis membekukan kondisi bisnis per tanggal
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-TWN-004 @UF-TWN-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi membekukan kondisi bisnis per tanggal diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-TWN-005 @UF-TWN-002 @positive @R1 @P0
  Scenario: membandingkan snapshot usaha deterministik
    Given analis memiliki izin dan prasyarat yang valid
    When analis membandingkan snapshot usaha deterministik
    Then selisih metrik memakai versi sumber dan waktu potong yang tercatat

  @BDD-TWN-006 @UF-TWN-002 @negative @boundary @recovery @R1 @P0
  Scenario: snapshot berasal dari tenant atau definisi metrik berbeda
    Given analis mencoba membandingkan snapshot usaha deterministik
    And snapshot berasal dari tenant atau definisi metrik berbeda
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
