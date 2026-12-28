@FG-35
Feature: menandai pemberitahuan sebagai dibaca

  @BDD-NTF-001 @UF-NTF-001 @positive @e2e @R1 @P0
  Scenario: menandai pemberitahuan sebagai dibaca
    Given anggota memiliki izin dan prasyarat yang valid
    When anggota menandai pemberitahuan sebagai dibaca
    Then jumlah belum dibaca berkurang sekali

  @BDD-NTF-002 @UF-NTF-001 @negative @boundary @R1 @P0
  Scenario: pemberitahuan milik akun lain
    Given anggota mencoba menandai pemberitahuan sebagai dibaca
    And pemberitahuan milik akun lain
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-NTF-003 @UF-NTF-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given anggota tidak berwenang untuk objek atau tenant yang diminta
    When anggota menandai pemberitahuan sebagai dibaca
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-NTF-004 @UF-NTF-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menandai pemberitahuan sebagai dibaca diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-NTF-005 @UF-NTF-002 @positive @R1 @P0
  Scenario: mengubah preferensi pemberitahuan per kategori
    Given anggota memiliki izin dan prasyarat yang valid
    When anggota mengubah preferensi pemberitahuan per kategori
    Then hanya kategori terpilih yang dikirim dan preferensi tersimpan per pengguna

  @BDD-NTF-006 @UF-NTF-002 @negative @boundary @recovery @R1 @P0
  Scenario: kategori tidak dikenal atau kanal tidak tersedia
    Given anggota mencoba mengubah preferensi pemberitahuan per kategori
    And kategori tidak dikenal atau kanal tidak tersedia
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
