Feature: Validasi konteks eksekusi agen

  @BDD-CTX-001 @UF-CTX-001 @FG-06 @R1 @P0
  Scenario: Validasi konteks eksekusi agen
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan ai-context
    Then Tolak ADMIN, akun nonaktif, bisnis asing, hak AI kosong dan kuota habis sebelum memanggil model
