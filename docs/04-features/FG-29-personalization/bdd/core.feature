@FG-29
Feature: memilih urutan kartu ringkasan

  @BDD-PER-001 @UF-PER-001 @positive @e2e @R1 @P0
  Scenario: memilih urutan kartu ringkasan
    Given anggota memiliki izin dan prasyarat yang valid
    When anggota memilih urutan kartu ringkasan
    Then urutan tersimpan hanya untuk akun sendiri

  @BDD-PER-002 @UF-PER-001 @negative @boundary @R1 @P0
  Scenario: kartu tidak diizinkan
    Given anggota mencoba memilih urutan kartu ringkasan
    And kartu tidak diizinkan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-PER-003 @UF-PER-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given anggota tidak berwenang untuk objek atau tenant yang diminta
    When anggota memilih urutan kartu ringkasan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-PER-004 @UF-PER-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi memilih urutan kartu ringkasan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-PER-005 @UF-PER-002 @positive @R1 @P0
  Scenario: mengembalikan personalisasi ke pengaturan awal
    Given anggota memiliki izin dan prasyarat yang valid
    When anggota mengembalikan personalisasi ke pengaturan awal
    Then urutan kartu dan kepadatan informasi kembali ke nilai awal tanpa mengubah data usaha

  @BDD-PER-006 @UF-PER-002 @negative @boundary @recovery @R1 @P0
  Scenario: kunci preferensi tidak dikenal atau skema profil berubah
    Given anggota mencoba mengembalikan personalisasi ke pengaturan awal
    And kunci preferensi tidak dikenal atau skema profil berubah
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
