@FG-25
Feature: mengunggah foto nota

  @BDD-MED-001 @UF-MED-001 @positive @e2e @R1 @P0
  Scenario: mengunggah foto nota
    Given operator memiliki izin dan prasyarat yang valid
    When operator mengunggah foto nota
    Then pratinjau menunggu konfirmasi tanpa pembukuan

  @BDD-MED-002 @UF-MED-001 @negative @boundary @R1 @P0
  Scenario: isi berkas berbeda dari tipe deklarasi
    Given operator mencoba mengunggah foto nota
    And isi berkas berbeda dari tipe deklarasi
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-MED-003 @UF-MED-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given operator tidak berwenang untuk objek atau tenant yang diminta
    When operator mengunggah foto nota
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-MED-004 @UF-MED-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mengunggah foto nota diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-MED-005 @UF-MED-002 @positive @R1 @P0
  Scenario: memperbaiki hasil ekstraksi nota sebelum konfirmasi
    Given operator memiliki izin dan prasyarat yang valid
    When operator memperbaiki hasil ekstraksi nota sebelum konfirmasi
    Then koreksi tampil pada pratinjau sebelum disimpan

  @BDD-MED-006 @UF-MED-002 @negative @boundary @recovery @R1 @P0
  Scenario: berkas tidak terbaca atau keyakinan di bawah ambang
    Given operator mencoba memperbaiki hasil ekstraksi nota sebelum konfirmasi
    And berkas tidak terbaca atau keyakinan di bawah ambang
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
