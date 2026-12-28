@FG-31
Feature: mengizinkan koneksi baca katalog

  @BDD-INT-001 @UF-INT-001 @positive @e2e @R1 @P0
  Scenario: mengizinkan koneksi baca katalog
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mengizinkan koneksi baca katalog
    Then koneksi mencatat cakupan dan waktu persetujuan

  @BDD-INT-002 @UF-INT-001 @negative @boundary @R1 @P0
  Scenario: penyedia meminta izin tulis
    Given pemilik mencoba mengizinkan koneksi baca katalog
    And penyedia meminta izin tulis
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-INT-003 @UF-INT-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik mengizinkan koneksi baca katalog
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-INT-004 @UF-INT-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mengizinkan koneksi baca katalog diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-INT-005 @UF-INT-002 @positive @R1 @P0
  Scenario: memutus koneksi penyedia eksternal
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik memutus koneksi penyedia eksternal
    Then rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti

  @BDD-INT-006 @UF-INT-002 @negative @boundary @recovery @R1 @P0
  Scenario: sinkronisasi aktif belum berhenti dengan aman
    Given pemilik mencoba memutus koneksi penyedia eksternal
    And sinkronisasi aktif belum berhenti dengan aman
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
