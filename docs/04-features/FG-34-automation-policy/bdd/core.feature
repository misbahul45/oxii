@FG-34
Feature: menetapkan batas persetujuan pengeluaran

  @BDD-POL-001 @UF-POL-001 @positive @e2e @approval @R1 @P0
  Scenario: menetapkan batas persetujuan pengeluaran
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menetapkan batas persetujuan pengeluaran
    Then versi kebijakan baru berlaku untuk usulan berikutnya

  @BDD-POL-002 @UF-POL-001 @negative @boundary @approval @R1 @P0
  Scenario: nilai ambang negatif
    Given pemilik mencoba menetapkan batas persetujuan pengeluaran
    And nilai ambang negatif
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-POL-003 @UF-POL-001 @authorization @tenant @approval @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik menetapkan batas persetujuan pengeluaran
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-POL-004 @UF-POL-001 @recovery @idempotency @approval @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menetapkan batas persetujuan pengeluaran diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-POL-005 @UF-POL-002 @positive @approval @R1 @P0
  Scenario: mengaktifkan revisi kebijakan baru
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mengaktifkan revisi kebijakan baru
    Then evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit

  @BDD-POL-006 @UF-POL-002 @negative @boundary @recovery @approval @R1 @P0
  Scenario: revisi tidak valid atau penyetuju tidak berwenang
    Given pemilik mencoba mengaktifkan revisi kebijakan baru
    And revisi tidak valid atau penyetuju tidak berwenang
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
