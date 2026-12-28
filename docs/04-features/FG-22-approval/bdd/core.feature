@FG-22
Feature: menyetujui versi usulan yang ditampilkan

  @BDD-APR-001 @UF-APR-001 @positive @e2e @approval @R1 @P0
  Scenario: menyetujui versi usulan yang ditampilkan
    Given penyetuju memiliki izin dan prasyarat yang valid
    When penyetuju menyetujui versi usulan yang ditampilkan
    Then keputusan terikat pada versi dan identitas penyetuju

  @BDD-APR-002 @UF-APR-001 @negative @boundary @approval @R1 @P0
  Scenario: versi berubah saat ditinjau
    Given penyetuju mencoba menyetujui versi usulan yang ditampilkan
    And versi berubah saat ditinjau
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-APR-003 @UF-APR-001 @authorization @tenant @approval @R1 @P0
  Scenario: akses tidak berwenang
    Given penyetuju tidak berwenang untuk objek atau tenant yang diminta
    When penyetuju menyetujui versi usulan yang ditampilkan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-APR-004 @UF-APR-001 @recovery @idempotency @approval @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menyetujui versi usulan yang ditampilkan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-APR-005 @UF-APR-001 @concurrency @idempotency @approval @R1 @P0
  Scenario: dua permintaan bersamaan
    Given dua aktor mengubah versi atau sumber yang sama
    When kedua permintaan diproses bersamaan
    Then satu keputusan otoritatif tercatat dan keputusan kedua ditolak sebagai versi usang

  @BDD-APR-006 @UF-APR-002 @positive @approval @R1 @P0
  Scenario: meminta revisi atas usulan yang belum layak
    Given penyetuju memiliki izin dan prasyarat yang valid
    When penyetuju meminta revisi atas usulan yang belum layak
    Then usulan kembali ke status revisi dengan alasan dan versi sumber

  @BDD-APR-007 @UF-APR-002 @negative @boundary @recovery @approval @R1 @P0
  Scenario: aktor bukan penyetuju atau usulan kedaluwarsa
    Given penyetuju mencoba meminta revisi atas usulan yang belum layak
    And aktor bukan penyetuju atau usulan kedaluwarsa
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
