@FG-22
Feature: konfirmasi USER dan eksekusi tindakan yang terkendali

  @BDD-APR-001 @UF-APR-001 @positive @e2e @approval @R1 @P0
  Scenario: USER yang benar mengonfirmasi tindakan
    Given AI mengusulkan tindakan untuk bisnis USER
    And USER meninjau kartu persetujuan berisi deskripsi tindakan, risiko, payload, versi payload, dan bukti integritas
    And USER telah melewati autentikasi ulang bila risiko tinggi
    When USER mengonfirmasi payload yang ditampilkan
    Then sistem memvalidasi identitas USER, kepemilikan bisnis, status akun, kebijakan, dan payload
    And keputusan terikat pada identitas USER serta versi payload yang ditinjau
    And sistem mengeksekusi hanya setelah otorisasi valid
    And sistem mencatat hasil serta memverifikasi outcome

  @BDD-APR-002 @UF-APR-001 @authorization @tenant @approval @R1 @P0
  Scenario: USER lain tidak dapat mengonfirmasi tindakan
    Given tindakan milik bisnis USER yang berbeda
    When USER lain mencoba mengonfirmasi tindakan tersebut
    Then sistem menolak konfirmasi tanpa efek samping atau kebocoran data

  @BDD-APR-003 @UF-APR-001 @authorization @admin @approval @R1 @P0
  Scenario: ADMIN tidak dapat mengonfirmasi melalui hak platform
    Given ADMIN memiliki hak administratif platform
    When ADMIN mencoba mengonfirmasi tindakan milik USER
    Then sistem menolak konfirmasi karena ADMIN bukan USER pemilik bisnis
    And tidak ada eksekusi atau akses ke payload privat

  @BDD-APR-004 @UF-APR-001 @negative @boundary @expired @approval @R1 @P0
  Scenario: konfirmasi kedaluwarsa ditolak
    Given USER memiliki konfirmasi yang telah melewati waktu kedaluwarsa
    When sistem memvalidasi konfirmasi sebelum eksekusi
    Then sistem menolak eksekusi dan meminta konfirmasi baru

  @BDD-APR-008 @UF-APR-001 @negative @boundary @payload @approval @R1 @P0
  Scenario: payload berubah memerlukan konfirmasi baru
    Given USER telah meninjau versi payload tertentu
    And payload atau hash berubah setelah tinjauan
    When sistem memvalidasi konfirmasi
    Then konfirmasi lama dinyatakan tidak berlaku
    And sistem meminta USER meninjau serta mengonfirmasi versi baru

  @BDD-APR-009 @UF-APR-001 @negative @canceled @approval @R1 @P0
  Scenario: tindakan canceled tidak dapat dieksekusi
    Given USER membatalkan usulan sebelum eksekusi
    When sistem memproses permintaan eksekusi untuk usulan tersebut
    Then sistem menolak eksekusi tanpa efek eksternal
    And alasan serta versi sumber tercatat untuk audit

  @BDD-APR-010 @UF-APR-001 @recovery @idempotency @approval @R1 @P0
  Scenario: eksekusi berulang tidak menggandakan efek
    Given tindakan telah dikonfirmasi dan dieksekusi dengan `Idempotency-Key` tertentu
    When permintaan eksekusi yang sama diproses ulang atau bersamaan
    Then hasil sebelumnya dikembalikan tanpa efek kedua
    And audit mencatat korelasi percobaan

  @BDD-APR-011 @UF-APR-001 @authorization @suspended @approval @R1 @P0
  Scenario: akun suspended tidak dapat mengeksekusi tindakan
    Given akun USER berstatus suspended
    And tindakan sebelumnya telah dikonfirmasi
    When sistem memvalidasi eksekusi
    Then sistem menolak eksekusi sebelum efek eksternal
    And sistem mencatat penolakan untuk audit

  @BDD-APR-005 @UF-APR-001 @concurrency @idempotency @approval @R1 @P0
  Scenario: dua permintaan bersamaan
    Given dua sesi USER yang sama mengubah versi atau sumber yang sama
    When kedua permintaan diproses bersamaan
    Then satu keputusan otoritatif tercatat dan keputusan kedua ditolak sebagai versi usang

  @BDD-APR-006 @UF-APR-002 @positive @approval @R1 @P0
  Scenario: meminta revisi atas usulan yang belum layak
    Given USER memiliki akun aktif dan prasyarat yang valid
    When USER meminta revisi atas usulan yang belum layak
    Then usulan kembali ke status revisi dengan alasan dan versi sumber tanpa eksekusi

  @BDD-APR-007 @UF-APR-002 @negative @boundary @recovery @approval @R1 @P0
  Scenario: USER bukan pemilik bisnis atau usulan kedaluwarsa
    Given USER mencoba meminta revisi atas usulan yang belum layak
    And USER bukan pemilik bisnis atau usulan kedaluwarsa
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
