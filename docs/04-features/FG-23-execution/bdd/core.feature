@FG-23
Feature: menjalankan usulan yang disetujui

  @BDD-EXE-001 @UF-EXE-001 @positive @e2e @R1 @P0
  Scenario: menjalankan usulan yang disetujui
    Given operator memiliki izin dan prasyarat yang valid
    When operator menjalankan usulan yang disetujui
    Then satu pekerjaan memiliki bukti hasil untuk versi tersebut

  @BDD-EXE-002 @UF-EXE-001 @negative @boundary @R1 @P0
  Scenario: persetujuan kedaluwarsa
    Given operator mencoba menjalankan usulan yang disetujui
    And persetujuan kedaluwarsa
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-EXE-003 @UF-EXE-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given operator tidak berwenang untuk objek atau tenant yang diminta
    When operator menjalankan usulan yang disetujui
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-EXE-004 @UF-EXE-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menjalankan usulan yang disetujui diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-EXE-005 @UF-EXE-001 @concurrency @idempotency @R1 @P0
  Scenario: dua permintaan bersamaan
    Given dua aktor mengubah versi atau sumber yang sama
    When kedua permintaan diproses bersamaan
    Then satu worker memperoleh lease dan efek eksternal tidak digandakan

  @BDD-EXE-006 @UF-EXE-002 @positive @R1 @P0
  Scenario: mencoba ulang langkah alur kerja yang gagal dengan aman
    Given operator memiliki izin dan prasyarat yang valid
    When operator mencoba ulang langkah alur kerja yang gagal dengan aman
    Then langkah gagal dilanjutkan tanpa mengulang langkah yang sudah selesai

  @BDD-EXE-007 @UF-EXE-002 @negative @boundary @recovery @R1 @P0
  Scenario: lease dimiliki worker lain atau batas percobaan tercapai
    Given operator mencoba mencoba ulang langkah alur kerja yang gagal dengan aman
    And lease dimiliki worker lain atau batas percobaan tercapai
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
