# Şifre Yöneticisi

## 1. Proje Ne Yapıyor?
- Bu proje basit bir şifre yöneticisi projesidir.
- ilk olarak sizden programa giriş yapmak için bir master şifre ister. Şifre 3 kez yanlış girilirse uygulama kapanır.
- Uygulamaya doğru master şifre ile giriş yaparsanız önünüze menü seçenekleri gelir.
- Menüde şifre ekleme, şifre silme, şifreleri listeleme ve uygulamadan çıkış yapma seçenekleri vardır. 
- Eklediğiniz şifreleri cryptography (Fernet) ile şifreler. Şifreleri çözen anahtar hiçbir yere kaydedilmez; her girişte master şifrenizden üretilir. Dosyalarınızı ele geçiren biri master şifrenizi bilmeden şifrelerinizi göremez.
- Şifreler yazılırken ekranda görünmez.
- Şifreleri silmek için ekranda çıkan, silmek istediğiniz id'ye denk gelen sayıyı yazıp silebilirsiniz.
- istediğinizde mevcut şifrelerinizi listeleyerek görebilirsiniz.

## 2. Nasıl Kurulur?
- Python 3.11.0 sürümü kullanılmıştır.

- Aşağıdaki requirements.txt dosyasını çalıştırın
```
pip install -r requirements.txt
```

## 3. Kullanılan Kütüphaneler

- sqlite3 (Python ile hazır gelir, kurman gerekmez)
- cryptography (Fernet)
- hashlib (Python ile hazır gelir; master şifreden anahtar üretmek için scrypt)
- getpass (Python ile hazır gelir; şifreleri ekranda göstermeden okumak için)
- os, sys, base64 (Python ile hazır gelir, kurman gerekmez)

## 4. Nasıl Kullanılır?

- Programı çalıştır
- İlk çalıştırmada master şifre oluşturmanız istenir
- Sonraki çalıştırmalarınızda sadece master şifreyi girmeniz istenir
- Ekrana çıkan numaraları seçerek şifre ekle , sil veya listele
- Şifre eklemek için site adı, kullanıcı adı ve şifrenizi girmeniz gerekli.
- Şifreleri silmek için ekranda çıkan, silmek istediğiniz id'ye denk gelen sayıyı yazıp silebilirsiniz.
- Şifreleri listele seçeneği ile mevcut şifrelerinizi görebilirsiniz.
- Çıkış yap

## 5. Güvenlik Notları

- Master şifre ve şifreler hiçbir yerde açık olarak saklanmaz. Master şifrenin özeti bile tutulmaz;
  doğruluğu, ondan üretilen anahtarla küçük bir doğrulama kaydının çözülebilmesiyle anlaşılır.
- Anahtar, tuzlu ve kasıtlı olarak yavaş olan **scrypt** ile üretilir; master şifreyi deneme yanılmayla
  bulmak çok zorlaşır.
- **Master şifrenizi unutursanız şifreleriniz kurtarılamaz.**
- `sifre_yoneticisi.db` kişisel verinizdir; `.gitignore` sayesinde repoya eklenmez. Paylaşmayın.

## 6. Eski Sürümden Geçiş

Eski sürüm şifreleri çözen anahtarı `anahtar.key` dosyasında açıkta tutuyordu ve master şifreyi tuzsuz
SHA-256 ile `master.hash` dosyasına yazıyordu. Bu dosyalar varken programı çalıştırınca mevcut master
şifreniz sorulur, kayıtlarınız yeni yöntemle yeniden şifrelenir ve `anahtar.key` ile `master.hash`
silinir. Master şifreniz 8 karakterden kısaysa yenisini belirlemeniz istenir.


