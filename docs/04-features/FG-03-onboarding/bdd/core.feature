@FG-03
Feature: mengonfirmasi jenis usaha dan target omzet

  @BDD-ONB-001 @UF-ONB-001 @positive @e2e @R1 @P0
  Scenario: mengonfirmasi jenis usaha dan target omzet
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mengonfirmasi jenis usaha dan target omzet
    Then profil menyimpan jawaban yang dikonfirmasi

  @BDD-ONB-002 @UF-ONB-001 @negative @boundary @R1 @P0
  Scenario: target omzet negatif
    Given pemilik mencoba mengonfirmasi jenis usaha dan target omzet
    And target omzet negatif
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-ONB-003 @UF-ONB-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik mengonfirmasi jenis usaha dan target omzet
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-ONB-004 @UF-ONB-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mengonfirmasi jenis usaha dan target omzet diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-ONB-005 @UF-ONB-002 @positive @R1 @P0
  Scenario: melengkapi profil usaha secara manual
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik melengkapi profil usaha secara manual
    Then nama, kategori, lokasi, dan target usaha tersimpan sebagai draf onboarding

  @BDD-ONB-006 @UF-ONB-002 @negative @boundary @recovery @R1 @P0
  Scenario: lokasi wajib kosong atau target tidak valid
    Given pemilik mencoba melengkapi profil usaha secara manual
    And lokasi wajib kosong atau target tidak valid
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
