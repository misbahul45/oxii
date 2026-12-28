@FG-33
Feature: mengundang anggota dengan peran terbatas

  @BDD-TEM-001 @UF-TEM-001 @positive @e2e @R1 @P0
  Scenario: mengundang anggota dengan peran terbatas
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mengundang anggota dengan peran terbatas
    Then undangan berlaku sekali dan memiliki tenggat

  @BDD-TEM-002 @UF-TEM-001 @negative @boundary @R1 @P0
  Scenario: penerima sudah menjadi anggota
    Given pemilik mencoba mengundang anggota dengan peran terbatas
    And penerima sudah menjadi anggota
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-TEM-003 @UF-TEM-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik mengundang anggota dengan peran terbatas
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-TEM-004 @UF-TEM-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mengundang anggota dengan peran terbatas diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-TEM-005 @UF-TEM-002 @positive @R1 @P0
  Scenario: menghapus anggota dan mencabut akses
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menghapus anggota dan mencabut akses
    Then akses anggota berhenti dan pekerjaan aktif dialihkan dengan jejak audit

  @BDD-TEM-006 @UF-TEM-002 @negative @boundary @recovery @R1 @P0
  Scenario: anggota pemilik tunggal atau pekerjaan penting belum dialihkan
    Given pemilik mencoba menghapus anggota dan mencabut akses
    And anggota pemilik tunggal atau pekerjaan penting belum dialihkan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
