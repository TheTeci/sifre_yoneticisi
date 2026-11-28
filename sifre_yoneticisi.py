"""Basit şifre yöneticisi (komut satırı).

Güvenlik:
- Şifreleri çözen anahtar hiçbir yere yazılmaz; her girişte ana şifreden üretilir
  (tuzlu ve kasıtlı olarak yavaş scrypt). Ana şifreyi bilmeyen, dosyaları ele geçirse bile
  şifreleri çözemez.
- Ana şifrenin kendisi ya da özeti saklanmaz. Doğruluğu, ana şifreden üretilen anahtarla
  şifrelenmiş küçük bir doğrulama kaydı çözülebiliyor mu diye bakılarak anlaşılır.
- Şifreler yazılırken ekranda görünmez (getpass).

Eski sürümden (anahtar.key + master.hash) geçiş ilk girişte kendiliğinden yapılır.
"""
import base64
import getpass
import hashlib
import os
import sqlite3 as sql
import sys

from cryptography.fernet import Fernet, InvalidToken

VERITABANI = "sifre_yoneticisi.db"
ESKI_ANAHTAR = "anahtar.key"     # eski sürüm: anahtar açıkta duruyordu
ESKI_HASH = "master.hash"        # eski sürüm: tuzsuz SHA-256
DOGRULAMA_METNI = b"sifre_yoneticisi"
DENEME_HAKKI = 3
EN_KISA_ANA_SIFRE = 8

fernet = None   # giriş yapılınca ana şifreden üretilen anahtarla oluşturulur


def baglan():
    conn = sql.connect(VERITABANI)
    conn.execute('''CREATE TABLE IF NOT EXISTS sifreler (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        site_adi TEXT NOT NULL,
        kullanici_adi TEXT NOT NULL,
        sifre TEXT NOT NULL
    )''')
    conn.execute("CREATE TABLE IF NOT EXISTS ayarlar (ad TEXT PRIMARY KEY, deger BLOB NOT NULL)")
    return conn


def ayar_oku(ad):
    conn = baglan()
    satir = conn.execute("SELECT deger FROM ayarlar WHERE ad = ?", (ad,)).fetchone()
    conn.close()
    return satir[0] if satir else None


def anahtar_uret(ana_sifre, tuz):
    """Ana şifreden Fernet anahtarı üretir (scrypt: deneme yanılmayı yavaşlatır)."""
    ham = hashlib.scrypt(ana_sifre.encode(), salt=tuz, n=2 ** 15, r=8, p=1, dklen=32, maxmem=128 * 1024 * 1024)
    return Fernet(base64.urlsafe_b64encode(ham))


def ana_sifre_kaydet(conn, ana_sifre):
    """Yeni tuz üretir, doğrulama kaydını yazar ve anahtarı döndürür."""
    tuz = os.urandom(16)
    yeni = anahtar_uret(ana_sifre, tuz)
    conn.execute("INSERT OR REPLACE INTO ayarlar (ad, deger) VALUES ('tuz', ?)", (tuz,))
    conn.execute("INSERT OR REPLACE INTO ayarlar (ad, deger) VALUES ('dogrulama', ?)",
                 (yeni.encrypt(DOGRULAMA_METNI),))
    return yeni


def yeni_ana_sifre_iste():
    while True:
        sifre = getpass.getpass(f"Yeni bir master şifre oluşturun (en az {EN_KISA_ANA_SIFRE} karakter): ")
        if len(sifre) < EN_KISA_ANA_SIFRE:
            print("Master şifre çok kısa.")
            continue
        if getpass.getpass("Master şifreyi tekrar girin: ") != sifre:
            print("Şifreler aynı değil, tekrar deneyin.")
            continue
        return sifre


def eski_surumden_tasi():
    """anahtar.key + master.hash kullanan eski sürümdeki kayıtları yeni biçime çevirir."""
    with open(ESKI_HASH, "r") as f:
        eski_hash = f.read().strip()
    with open(ESKI_ANAHTAR, "rb") as f:
        eski = Fernet(f.read())
    print("Eski sürümden kalan kayıtlar bulundu; daha güvenli biçime taşınacak.")
    for deneme in range(DENEME_HAKKI):
        girilen = getpass.getpass("Mevcut master şifrenizi girin: ")
        if hashlib.sha256(girilen.encode()).hexdigest() == eski_hash:
            break
        print("Hatalı master şifre. Lütfen tekrar deneyin.")
    else:
        return False
    if len(girilen) < EN_KISA_ANA_SIFRE:
        print(f"Master şifreniz {EN_KISA_ANA_SIFRE} karakterden kısa; lütfen yenisini belirleyin.")
        girilen = yeni_ana_sifre_iste()
    global fernet
    conn = baglan()
    try:
        yeni = ana_sifre_kaydet(conn, girilen)
        for id_, sifre_encrypted in conn.execute("SELECT id, sifre FROM sifreler").fetchall():
            acik = eski.decrypt(sifre_encrypted)
            conn.execute("UPDATE sifreler SET sifre = ? WHERE id = ?", (yeni.encrypt(acik), id_))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    # Kayıtlar yeni anahtarla şifrelendikten sonra eski, açıktaki anahtar silinir
    os.remove(ESKI_ANAHTAR)
    os.remove(ESKI_HASH)
    fernet = yeni
    print("Kayıtlar taşındı; eski anahtar dosyası silindi.")
    return True


def master_sifre_kontrol():
    global fernet
    tuz = ayar_oku("tuz")
    if tuz is None:
        if os.path.exists(ESKI_ANAHTAR) and os.path.exists(ESKI_HASH):
            if not eski_surumden_tasi():
                print(f"{DENEME_HAKKI} hatalı giriş yaptınız. Programdan çıkılıyor.")
                return
        else:
            sifre = yeni_ana_sifre_iste()
            conn = baglan()
            fernet = ana_sifre_kaydet(conn, sifre)
            conn.commit()
            conn.close()
            print("Master şifre başarıyla oluşturuldu. Unutursanız şifreleriniz kurtarılamaz.")
        ana_menu()
        return

    dogrulama = ayar_oku("dogrulama")
    for deneme in range(DENEME_HAKKI):
        aday = anahtar_uret(getpass.getpass("Master şifrenizi girin: "), tuz)
        try:
            if aday.decrypt(dogrulama) == DOGRULAMA_METNI:
                fernet = aday
                print("Master şifre doğrulandı.")
                ana_menu()
                return
        except InvalidToken:
            pass
        print("Hatalı master şifre. Lütfen tekrar deneyin.")
    print(f"{DENEME_HAKKI} hatalı giriş yaptınız. Programdan çıkılıyor.")


def sifre_ekle(site_adi, kullanici_adi, sifre):
    conn = baglan()
    sifre_encrypted = fernet.encrypt(sifre.encode())
    conn.execute("INSERT INTO sifreler (site_adi, kullanici_adi, sifre) VALUES (?, ?, ?)",
                 (site_adi, kullanici_adi, sifre_encrypted))
    conn.commit()
    conn.close()


def sifre_listele():
    conn = baglan()
    sifreler = conn.execute("SELECT id, site_adi, kullanici_adi, sifre FROM sifreler").fetchall()
    conn.close()
    if not sifreler:
        print("\nKayıtlı şifre bulunamadı.")
        return
    print("\nKayıtlı Şifreler:")
    for id_, site_adi, kullanici_adi, sifre_encrypted in sifreler:
        sifre_decrypted = fernet.decrypt(sifre_encrypted).decode()
        print(f"İd: {id_}, Site: {site_adi}, Kullanıcı Adı: {kullanici_adi}, Şifre: {sifre_decrypted}")


def sifre_sil(id_):
    try:
        id_ = int(id_)
    except ValueError:
        print("Geçerli bir ID girin.")
        return
    conn = baglan()
    silinen = conn.execute("DELETE FROM sifreler WHERE id = ?", (id_,)).rowcount
    conn.commit()
    conn.close()
    print("Şifre başarıyla silindi." if silinen else "Belirtilen ID ile eşleşen bir şifre bulunamadı.")


def ana_menu():
    while True:
        print("\nŞifre Yöneticisi")
        print("1. Şifre Ekle")
        print("2. Şifreleri Listele")
        print("3. Şifre Sil")
        print("4. Çıkış")

        secim = input("Seçiminizi yapın (1-4): ")

        if secim == '1':
            site_adi = input("Site Adı: ")
            kullanici_adi = input("Kullanıcı Adı: ")
            sifre = getpass.getpass("Şifre (yazarken görünmez): ")
            sifre_ekle(site_adi, kullanici_adi, sifre)
            print("Şifre başarıyla eklendi.")
        elif secim == '2':
            sifre_listele()
        elif secim == '3':
            sifre_listele()
            sifre_sil(input("Silmek istediğiniz şifrenin ID'si: "))
        elif secim == '4':
            print("Çıkış yapılıyor...")
            sys.exit()


if __name__ == "__main__":
    master_sifre_kontrol()
