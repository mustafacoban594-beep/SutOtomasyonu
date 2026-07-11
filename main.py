import flet as ft
import datetime
import json
import os
import urllib.request
import urllib.error

# ==========================================
# 1. AYARLAR, FİYAT VE GÜVENLİK
# ==========================================
FIREBASE_URL = "" 
DOSYA_ADI = "sut_veritabani.json"
VARSAYILAN_LITRE_FIYATI = 15.50 

# ==========================================
# 2. VERİTABANI VE HAFIZA YÖNETİMİ
# ==========================================
kullanicilar = {}
sut_kayitlari = []
siparis_kayitlari = []
duyuru_kayitlari = []

def varsayilan_kullanicilari_yukle():
    global kullanicilar
    if not kullanicilar:
        kullanicilar = {
            "toplayici1": {"sifre": "1234", "rol": "yonetici", "isim": "Ahmet (Yönetici)", "profil_url": "", "ozel_fiyat": None, "tc_no": "", "telefon": "", "iban": ""}, 
            "mustahsil1": {"sifre": "5555", "rol": "mustahsil", "isim": "Mehmet Amca", "profil_url": "", "ozel_fiyat": None, "tc_no": "", "telefon": "", "iban": ""},
            "mustahsil2": {"sifre": "6666", "rol": "mustahsil", "isim": "Ayşe Teyze", "profil_url": "", "ozel_fiyat": 16.00, "tc_no": "", "telefon": "", "iban": ""}
        }

def verileri_yukle():
    global kullanicilar, sut_kayitlari, siparis_kayitlari, duyuru_kayitlari
    veri = {}
    if FIREBASE_URL:
        try:
            req = urllib.request.Request(FIREBASE_URL + ".json")
            with urllib.request.urlopen(req) as response:
                veri = json.loads(response.read().decode('utf-8')) or {}
        except Exception:
            pass
            
    if not veri and os.path.exists(DOSYA_ADI):
        with open(DOSYA_ADI, "r", encoding="utf-8") as dosya:
            veri = json.load(dosya)

    kullanicilar = veri.get("kullanicilar", {})
    sut_kayitlari = veri.get("sut", [])
    siparis_kayitlari = veri.get("siparis", [])
    duyuru_kayitlari = veri.get("duyuru", [])
    varsayilan_kullanicilari_yukle() 

def verileri_kaydet():
    kaydedilecek_veri = {"kullanicilar": kullanicilar, "sut": sut_kayitlari, "siparis": siparis_kayitlari, "duyuru": duyuru_kayitlari}
    if FIREBASE_URL:
        try:
            req = urllib.request.Request(FIREBASE_URL + ".json", data=json.dumps(kaydedilecek_veri).encode('utf-8'), method='PUT')
            urllib.request.urlopen(req)
        except Exception:
            pass
    with open(DOSYA_ADI, "w", encoding="utf-8") as dosya:
        json.dump(kaydedilecek_veri, dosya, ensure_ascii=False, indent=4)

# ==========================================
# 3. GÖRSEL ARAYÜZ (GUI) MOTORU
# ==========================================
def ana_ekran(page: ft.Page):
    page.title = "Süt Toplama Sistemi"
    page.vertical_alignment = ft.MainAxisAlignment.START 
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = "adaptive" 
    
    verileri_yukle()

    def profil_bileseni_olustur(kisi_id, isim):
        p_url = kullanicilar[kisi_id].get("profil_url", "")
        return ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.CircleAvatar(
                    foreground_image_url=p_url if p_url else None,
                    content=ft.Text(isim[0].upper(), size=24) if not p_url else None,
                    radius=40,
                    bgcolor="blue" if not p_url else ft.colors.TRANSPARENT,
                    color="white"
                ),
            ]
        )

    # =====================================================
    # MÜSTAHSİL EKRANLARI
    # =====================================================
    def mustahsil_sut_goster(kisi_id, isim):
        page.clean()
        su_an_ay_yil = datetime.datetime.now().strftime("%m-%Y")
        liste_sutunu = ft.Column(spacing=10, width=350)
        toplam_litre = 0
        toplam_kazanc = 0.0
        
        for kayit in sut_kayitlari:
            if kayit["mustahsil_id"] == kisi_id and kayit["tarih"][3:] == su_an_ay_yil:
                toplam_litre += kayit["litre"]
                fiyat = kayit.get("fiyat", VARSAYILAN_LITRE_FIYATI)
                tutar = kayit["litre"] * fiyat
                toplam_kazanc += tutar
                
                liste_sutunu.controls.append(ft.Card(elevation=3, content=ft.Container(padding=10, content=ft.ListTile(leading=ft.Icon(ft.icons.WATER_DROP, color="blue"), title=ft.Text(f"{kayit['litre']} Litre", weight="bold"), subtitle=ft.Text(f"{kayit['tarih']} ({kayit['zaman_dilimi']}) | {fiyat} TL/L"), trailing=ft.Text(f"{tutar:,.2f} TL", color="green", weight="bold")))))
                
        if toplam_litre == 0:
            liste_sutunu.controls.append(ft.Text("Bu ay henüz süt vermediniz.", color="red"))
            
        page.add(ft.Text("\n"), ft.Text("🥛 BU AY VERDİĞİM SÜTLER", size=22, color="blue", weight="bold"), ft.Text(f"Toplam Verilen: {toplam_litre} L", size=16), ft.Text(f"💰 Brüt Hakediş: {toplam_kazanc:,.2f} TL", size=18, weight="bold", color="green"), ft.Divider(height=10, color="grey"), liste_sutunu, ft.Text("\n"), ft.ElevatedButton("⬅️ Geri Dön", on_click=lambda e: mustahsil_menuyu_ciz(kisi_id, isim), width=300, color="red"))
        page.update()

    def mustahsil_siparis_sayfasi(kisi_id, isim):
        page.clean()
        talep_kutusu = ft.TextField(label="Talebinizi Yazın", width=300)
        mesaj_alani = ft.Text(value="", size=14, weight="bold")
        liste_sutunu = ft.Column(spacing=10, width=350)

        def siparis_listesini_guncelle():
            liste_sutunu.controls.clear()
            talepler_var = False
            for siparis in reversed(siparis_kayitlari):
                if siparis["mustahsil_id"] == kisi_id:
                    talepler_var = True
                    renk = "green" if siparis['durum'] == "Onaylandı" else ("red" if siparis['durum'] == "Reddedildi" else "orange")
                    liste_sutunu.controls.append(ft.Card(elevation=2, content=ft.Container(padding=10, content=ft.ListTile(leading=ft.Icon(ft.icons.SHOPPING_CART, color="purple"), title=ft.Text(siparis['detay'], weight="bold"), subtitle=ft.Text(siparis['tarih']), trailing=ft.Text(siparis['durum'], color=renk, weight="bold")))))
            if not talepler_var:
                liste_sutunu.controls.append(ft.Text("Geçmiş talebiniz bulunmuyor.", color="grey"))

        siparis_listesini_guncelle()

        def talep_gonder(e):
            if not talep_kutusu.value:
                mesaj_alani.value, mesaj_alani.color = "Lütfen boş bırakmayın!", "red"
            else:
                siparis_kayitlari.append({"mustahsil_id": kisi_id, "isim": isim, "detay": talep_kutusu.value, "tarih": datetime.datetime.now().strftime("%d-%m-%Y"), "durum": "Bekliyor"})
                verileri_kaydet()
                mesaj_alani.value, mesaj_alani.color = "✅ Talebiniz iletildi!", "green"
                talep_kutusu.value = ""
                siparis_listesini_guncelle()
            page.update()

        page.add(ft.Text("\n"), ft.Text("📦 SİPARİŞ VE AVANS", size=22, color="blue", weight="bold"), talep_kutusu, ft.ElevatedButton("Talebi Gönder", on_click=talep_gonder, width=300, bgcolor="green", color="white"), mesaj_alani, ft.Divider(height=20, color="grey"), ft.Text("Geçmiş Talepleriniz:", weight="bold"), liste_sutunu, ft.ElevatedButton("⬅️ Geri Dön", on_click=lambda e: mustahsil_menuyu_ciz(kisi_id, isim), width=300, color="red"))
        page.update()
      # YENİ EKLENEN TC, TELEFON VE IBAN KUTULARI
    def mustahsil_ayarlar_sayfasi(kisi_id, isim):
        page.clean()
        guncel_bilgi = kullanicilar[kisi_id]
        
        isim_kutusu = ft.TextField(label="Adınız Soyadınız", value=guncel_bilgi["isim"], width=300)
        tc_kutusu = ft.TextField(label="TC Kimlik No (İsteğe Bağlı)", value=guncel_bilgi.get("tc_no", ""), width=300, keyboard_type=ft.KeyboardType.NUMBER, max_length=11)
        tel_kutusu = ft.TextField(label="Telefon No (Örn: 05xx)", value=guncel_bilgi.get("telefon", ""), width=300, keyboard_type=ft.KeyboardType.PHONE)
        iban_kutusu = ft.TextField(label="Banka IBAN (Örn: TR...)", value=guncel_bilgi.get("iban", ""), width=300)
        
        url_kutusu = ft.TextField(label="Profil Fotoğrafı URL (Link)", value=guncel_bilgi.get("profil_url", ""), width=300)
        sifre_kutusu = ft.TextField(label="Şifreniz (Değiştirmek için silip yazın)", value=guncel_bilgi["sifre"], password=True, can_reveal_password=True, width=300)
        mesaj = ft.Text(value="", size=14, weight="bold")
        
        def ayarlari_kaydet(e):
            if len(sifre_kutusu.value) < 4 or not isim_kutusu.value:
                mesaj.value, mesaj.color = "❌ İsim boş olamaz ve şifre en az 4 hane olmalı!", "red"
            else:
                kullanicilar[kisi_id]["isim"] = isim_kutusu.value
                kullanicilar[kisi_id]["profil_url"] = url_kutusu.value
                kullanicilar[kisi_id]["sifre"] = sifre_kutusu.value
                kullanicilar[kisi_id]["tc_no"] = tc_kutusu.value
                kullanicilar[kisi_id]["telefon"] = tel_kutusu.value
                kullanicilar[kisi_id]["iban"] = iban_kutusu.value
                
                verileri_kaydet()
                mesaj.value, mesaj.color = "✅ Profil ayarlarınız güncellendi!", "green"
            page.update()

        page.add(
            ft.Text("\n"), ft.Text("⚙️ PROFİL VE KİŞİSEL BİLGİLER", size=22, color="blue", weight="bold"), 
            profil_bileseni_olustur(kisi_id, isim),
            isim_kutusu, tc_kutusu, tel_kutusu, iban_kutusu, url_kutusu, sifre_kutusu, 
            ft.ElevatedButton("💾 Ayarları Kaydet", on_click=ayarlari_kaydet, width=300, bgcolor="orange", color="white"), 
            mesaj, ft.Text("\n"), 
            ft.ElevatedButton("⬅️ Geri Dön", on_click=lambda e: mustahsil_menuyu_ciz(kisi_id, kullanicilar[kisi_id]["isim"]), width=300, color="red")
        )
        page.update()

    def mustahsil_duyuru_goster(kisi_id, isim):
        page.clean()
        liste_sutunu = ft.Column(spacing=10, width=350)
        if not duyuru_kayitlari:
            liste_sutunu.controls.append(ft.Text("Şu an yeni bir duyuru yok.", color="grey"))
        else:
            for duyuru in reversed(duyuru_kayitlari):
                liste_sutunu.controls.append(ft.Card(elevation=3, color=ft.colors.YELLOW_50, content=ft.Container(padding=10, content=ft.ListTile(leading=ft.Icon(ft.icons.CAMPAIGN, color="red"), title=ft.Text(duyuru['mesaj'], weight="bold"), subtitle=ft.Text(f"{duyuru['tarih']} - {duyuru['saat']}")))))
        page.add(ft.Text("\n"), ft.Text("📢 DUYURULAR", size=22, color="blue", weight="bold"), liste_sutunu, ft.ElevatedButton("⬅️ Geri Dön", on_click=lambda e: mustahsil_menuyu_ciz(kisi_id, isim), width=300, color="red"))
        page.update()

    def mustahsil_gecmis_aylar(kisi_id, isim):
        page.clean()
        aylar = set([kayit["tarih"][3:] for kayit in sut_kayitlari if kayit["mustahsil_id"] == kisi_id])
        ay_secim_kutusu = ft.Dropdown(label="Ay Seçin", options=[ft.dropdown.Option(ay) for ay in sorted(aylar, reverse=True)], width=300)
        sonuc_sutunu = ft.Column(spacing=10, width=350)

        def sorgula_basildi(e):
            secilen_ay = ay_secim_kutusu.value
            sonuc_sutunu.controls.clear()
            if secilen_ay:
                toplam_litre = 0
                toplam_kazanc = 0.0
                for kayit in sut_kayitlari:
                    if kayit["mustahsil_id"] == kisi_id and kayit["tarih"][3:] == secilen_ay:
                        toplam_litre += kayit["litre"]
                        fiyat = kayit.get("fiyat", VARSAYILAN_LITRE_FIYATI)
                        toplam_kazanc += (kayit["litre"] * fiyat)
                        sonuc_sutunu.controls.append(ft.ListTile(leading=ft.Icon(ft.icons.CHECK, color="green"), title=ft.Text(f"{kayit['litre']} L ({kayit['zaman_dilimi']})"), subtitle=ft.Text(kayit['tarih'])))
                if toplam_litre > 0:
                    sonuc_sutunu.controls.insert(0, ft.Text(f"Toplam: {toplam_litre} L | Kazanç: {toplam_kazanc:,.2f} TL", size=16, weight="bold", color="blue"))
            page.update()
        page.add(ft.Text("\n"), ft.Text("🗓️ GEÇMİŞ AYLAR", size=22, color="blue", weight="bold"), ay_secim_kutusu, ft.ElevatedButton("🔍 Sorgula", on_click=sorgula_basildi, width=300, bgcolor="blue", color="white"), sonuc_sutunu, ft.ElevatedButton("⬅️ Geri Dön", on_click=lambda e: mustahsil_menuyu_ciz(kisi_id, isim), width=300, color="red"))
        page.update()

    def mustahsil_menuyu_ciz(kisi_id, isim):
        page.clean()
        page.add(
            ft.Text("\n"), 
            profil_bileseni_olustur(kisi_id, isim),
            ft.Text(f"Hoş Geldin,\n{isim}", size=24, weight="bold", color="purple", text_align="center"),
            ft.ElevatedButton("1. Bu Ay Verdiğim Sütler", width=300, height=50, on_click=lambda e: mustahsil_sut_goster(kisi_id, isim)),
            ft.ElevatedButton("2. Sipariş Ver / Avans İste", width=300, height=50, on_click=lambda e: mustahsil_siparis_sayfasi(kisi_id, isim)),
            ft.ElevatedButton("3. Duyuruları Gör", width=300, height=50, on_click=lambda e: mustahsil_duyuru_goster(kisi_id, isim)),
            ft.ElevatedButton("4. Geçmiş Aylar", width=300, height=50, on_click=lambda e: mustahsil_gecmis_aylar(kisi_id, isim)),
            ft.ElevatedButton("5. Kişisel Bilgiler / Ayarlar", width=300, height=50, icon=ft.icons.SETTINGS, on_click=lambda e: mustahsil_ayarlar_sayfasi(kisi_id, isim)),
            ft.Text("\n"), ft.ElevatedButton("Çıkış Yap", width=300, height=50, color="red", on_click=giris_ekranini_ciz)
        )
        page.update()


    # =====================================================
    # SAHA (TOPLAYICI / PERSONEL / YÖNETİCİ) EKRANLARI
    # =====================================================
    
    def ozel_fiyat_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        m_secenekler = [ft.dropdown.Option(key=k, text=v['isim']) for k, v in kullanicilar.items() if v["rol"] == "mustahsil"]
        secim_kutusu = ft.Dropdown(label="Müstahsil Seçin", options=m_secenekler, width=300)
        fiyat_kutusu = ft.TextField(label="Yeni Fiyat (Örn: 16.50)", width=300, keyboard_type=ft.KeyboardType.NUMBER)
        mesaj = ft.Text(value="", size=14, weight="bold")
        
        def mustahsil_secildi(e):
            mevcut = kullanicilar[secim_kutusu.value].get("ozel_fiyat")
            fiyat_kutusu.value = str(mevcut) if mevcut else str(VARSAYILAN_LITRE_FIYATI)
            page.update()
            
        secim_kutusu.on_change = mustahsil_secildi

        def fiyati_kaydet(e):
            if not secim_kutusu.value or not fiyat_kutusu.value:
                mesaj.value, mesaj.color = "Lütfen alanları doldurun!", "red"
            else:
                try:
                    yeni_fiyat = float(fiyat_kutusu.value)
                    kullanicilar[secim_kutusu.value]["ozel_fiyat"] = yeni_fiyat
                    verileri_kaydet()
                    mesaj.value, mesaj.color = f"✅ Yeni fiyat {yeni_fiyat} TL olarak ayarlandı!", "green"
                except ValueError:
                    mesaj.value, mesaj.color = "❌ Hatalı sayı formatı!", "red"
            page.update()

        page.add(ft.Text("\n"), ft.Text("💰 ÖZEL FİYATLANDIRMA", size=24, color="green", weight="bold"), ft.Text(f"Sistem Varsayılan Fiyatı: {VARSAYILAN_LITRE_FIYATI} TL", color="grey"), secim_kutusu, fiyat_kutusu, ft.ElevatedButton("Fiyatı Kaydet", on_click=fiyati_kaydet, width=300, height=50, bgcolor="green", color="white"), mesaj, ft.Text("\n"), ft.ElevatedButton("⬅️ Ana Menüye Dön", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def kullanici_yonetimi_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        liste_sutunu = ft.Column(spacing=10, width=350)
        
        def kullanici_sil_tetiklendi(k_adi):
            kullanicilar.pop(k_adi, None)
            verileri_kaydet() 
            kullanici_yonetimi_sayfasini_ac(kisi_id, isim, rol) 
            
        for k_adi, bilgi in kullanicilar.items():
            # YÖNETİCİ EKRANINDA KİŞİSEL BİLGİLERİ (TC/TEL/IBAN) LİSTELEME ÖZELLİĞİ EKLENDİ
            k_tc = bilgi.get("tc_no", "Yok")
            k_tel = bilgi.get("telefon", "Yok")
            k_iban = bilgi.get("iban", "Yok")
            ek_bilgi = f"\nTC: {k_tc} | Tel: {k_tel}\nIBAN: {k_iban}"

            if bilgi["rol"] == "yonetici":
                liste_sutunu.controls.append(ft.Card(elevation=2, content=ft.Container(padding=10, content=ft.ListTile(leading=ft.Icon(ft.icons.ADMIN_PANEL_SETTINGS, color="blue"), title=ft.Text(bilgi["isim"], weight="bold"), subtitle=ft.Text(f"Kullanıcı Adı: {k_adi}")))))
            else:
                ikon = ft.icons.BADGE if bilgi["rol"] == "personel" else ft.icons.AGRICULTURE
                liste_sutunu.controls.append(ft.Card(elevation=4, content=ft.Container(padding=10, content=ft.ListTile(leading=ft.Icon(ikon, color="orange"), title=ft.Text(bilgi["isim"], weight="bold"), subtitle=ft.Text(f"Rol: {bilgi['rol']}{ek_bilgi}"), trailing=ft.IconButton(icon=ft.icons.DELETE_FOREVER, icon_color="red", on_click=lambda e, k=k_adi: kullanici_sil_tetiklendi(k))))))
                
        page.add(ft.Text("\n"), ft.Text("👥 ÜYE YÖNETİMİ", size=22, color="blue", weight="bold"), liste_sutunu, ft.ElevatedButton("⬅️ Ana Menüye Dön", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def personel_ekle_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        kadi_kutusu = ft.TextField(label="Kullanıcı Adı", width=300)
        isim_kutusu = ft.TextField(label="Personel Adı", width=300)
        sifre_kutusu = ft.TextField(label="Şifre Belirle", password=True, can_reveal_password=True, width=300)
        mesaj = ft.Text(value="", size=14, weight="bold")
        def kaydet_basildi(e):
            k_adi = kadi_kutusu.value.strip().lower() 
            if not k_adi or not isim_kutusu.value or not sifre_kutusu.value:
                mesaj.value, mesaj.color = "Eksik alan var!", "red"
            elif k_adi in kullanicilar:
                mesaj.value, mesaj.color = "Kullanıcı adı kullanımda!", "red"
            else:
                kullanicilar[k_adi] = {"sifre": sifre_kutusu.value, "rol": "personel", "isim": isim_kutusu.value, "profil_url": ""}
                verileri_kaydet()
                mesaj.value, mesaj.color = "✅ Personel eklendi!", "green"
            page.update()
        page.add(ft.Text("\n"), ft.Text("👷 PERSONEL EKLE", size=24, color="purple", weight="bold"), kadi_kutusu, isim_kutusu, sifre_kutusu, ft.ElevatedButton("Kaydet", on_click=kaydet_basildi, width=300, bgcolor="green", color="white"), mesaj, ft.ElevatedButton("⬅️ Ana Menüye Dön", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def yeni_mustahsil_ekle_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        kadi_kutusu = ft.TextField(label="Kullanıcı Adı", width=300)
        isim_kutusu = ft.TextField(label="Ad Soyad", width=300)
        sifre_kutusu = ft.TextField(label="Geçici Şifre", password=True, can_reveal_password=True, width=300)
        mesaj = ft.Text(value="", size=14, weight="bold")
        def kaydet_basildi(e):
            k_adi = kadi_kutusu.value.strip().lower() 
            if not k_adi or not isim_kutusu.value or not sifre_kutusu.value:
                mesaj.value, mesaj.color = "Eksik bilgi!", "red"
            elif k_adi in kullanicilar:
                mesaj.value, mesaj.color = "Bu kullanıcı var!", "red"
            else:
                kullanicilar[k_adi] = {"sifre": sifre_kutusu.value, "rol": "mustahsil", "isim": isim_kutusu.value, "profil_url": "", "ozel_fiyat": None, "tc_no": "", "telefon": "", "iban": ""}
                verileri_kaydet()
                mesaj.value, mesaj.color = "✅ Müstahsil eklendi!", "green"
            page.update()
        page.add(ft.Text("\n"), ft.Text("👤 MÜSTAHSİL EKLE", size=24, color="orange", weight="bold"), kadi_kutusu, isim_kutusu, sifre_kutusu, ft.ElevatedButton("Kaydet", on_click=kaydet_basildi, width=300, bgcolor="green", color="white"), mesaj, ft.ElevatedButton("⬅️ Ana Menüye Dön", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def siparisleri_goster_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        liste_sutunu = ft.Column(spacing=10, width=350)
        def siparis_durum_guncelle(siparis_ref, yeni_durum):
            siparis_ref['durum'] = yeni_durum
            verileri_kaydet()
            siparisleri_goster_sayfasini_ac(kisi_id, isim, rol)
        if not siparis_kayitlari:
            liste_sutunu.controls.append(ft.Text("Bekleyen talep yok.", color="green", size=16))
        else:
            for siparis in reversed(siparis_kayitlari):
                renk = "green" if siparis['durum'] == "Onaylandı" else ("red" if siparis['durum'] == "Reddedildi" else "orange")
                kart_icerigi = [ft.ListTile(leading=ft.Icon(ft.icons.SHOPPING_CART, color="orange"), title=ft.Text(f"{siparis['isim']}", weight="bold"), subtitle=ft.Text(f"Talep: {siparis['detay']}\nTarih: {siparis['tarih']}"), trailing=ft.Text(siparis['durum'], color=renk, weight="bold"))]
                if siparis['durum'] == "Bekliyor":
                    kart_icerigi.append(ft.Row(alignment=ft.MainAxisAlignment.END, controls=[ft.TextButton("Reddet", icon=ft.icons.CANCEL, icon_color="red", on_click=lambda e, s=siparis: siparis_durum_guncelle(s, "Reddedildi")), ft.TextButton("Onayla", icon=ft.icons.CHECK, icon_color="green", on_click=lambda e, s=siparis: siparis_durum_guncelle(s, "Onaylandı"))]))
                liste_sutunu.controls.append(ft.Card(elevation=4, content=ft.Container(padding=10, content=ft.Column(controls=kart_icerigi))))
        page.add(ft.Text("\n"), ft.Text("📦 SİPARİŞ ONAY", size=22, color="blue", weight="bold"), liste_sutunu, ft.ElevatedButton("⬅️ Ana Menüye Dön", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def toplamlari_goster_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        su_an_ay_yil = datetime.datetime.now().strftime("%m-%Y")
        toplamlar = {} 
        
        for kayit in sut_kayitlari:
            if kayit["tarih"][3:] == su_an_ay_yil:
                k_ismi = kayit["isim"]
                if k_ismi not in toplamlar: toplamlar[k_ismi] = {"litre": 0, "tutar": 0}
                toplamlar[k_ismi]["litre"] += kayit["litre"]
                fiyat = kayit.get("fiyat", VARSAYILAN_LITRE_FIYATI)
                toplamlar[k_ismi]["tutar"] += (kayit["litre"] * fiyat)
                
        liste_sutunu = ft.Column(spacing=10, width=350)
        if not toplamlar:
            liste_sutunu.controls.append(ft.Text("Süt girilmedi.", color="red", size=16))
        else:
            for m_isim, veri in toplamlar.items():
                liste_sutunu.controls.append(ft.Card(elevation=5, content=ft.Container(padding=10, content=ft.ListTile(leading=ft.Icon(ft.icons.PERSON, color="green"), title=ft.Text(m_isim, weight="bold"), subtitle=ft.Text(f"Hakediş: {veri['tutar']:,.2f} TL"), trailing=ft.Text(f"{veri['litre']} L", color="blue", weight="bold")))))
        page.add(ft.Text("\n"), ft.Text("📊 BU AYKİ TOPLAMLAR", size=24, color="blue", weight="bold"), liste_sutunu, ft.ElevatedButton("⬅️ Ana Menüye Dön", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def sut_giris_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        secim_kutusu = ft.Dropdown(label="Müstahsil Seçin", options=[ft.dropdown.Option(key=k, text=v['isim']) for k, v in kullanicilar.items() if v["rol"] == "mustahsil"], width=300)
        litre_kutusu = ft.TextField(label="Kaç Litre Süt?", width=300, keyboard_type=ft.KeyboardType.NUMBER)
        bilgi_alani = ft.Text(value="", size=14, color="grey")
        mesaj_alani_sut = ft.Text(value="", size=16, weight="bold")
        
        def mustahsil_secildi(e):
            secilen_kisi = kullanicilar[secim_kutusu.value]
            aktif_fiyat = secilen_kisi.get("ozel_fiyat") or VARSAYILAN_LITRE_FIYATI
            bilgi_alani.value = f"Uygulanan Alış Fiyatı: {aktif_fiyat} TL/L"
            page.update()
            
        secim_kutusu.on_change = mustahsil_secildi
        
        def kaydet_basildi(e):
            secilen_id = secim_kutusu.value
            if not secilen_id or not litre_kutusu.value:
                mesaj_alani_sut.value, mesaj_alani_sut.color = "❌ Seçim/Litre boş olamaz!", "red"
            else:
                try:
                    litre = float(litre_kutusu.value)
                    su_an = datetime.datetime.now()
                    uygulanan_fiyat = kullanicilar[secilen_id].get("ozel_fiyat") or VARSAYILAN_LITRE_FIYATI
sut_kayitlari.append({
                        "mustahsil_id": secilen_id, "isim": kullanicilar[secilen_id]["isim"], "litre": litre, "fiyat": uygulanan_fiyat, "tarih": su_an.strftime("%d-%m-%Y"), "zaman_dilimi": "Sabah" if su_an.hour < 14 else "Akşam", "saat": su_an.strftime("%H:%M")
                    })
                    verileri_kaydet()
                    mesaj_alani_sut.value, mesaj_alani_sut.color = f"✅ {litre} L Kaydedildi! Tutar: {litre * uygulanan_fiyat:,.2f} TL", "green"
                    litre_kutusu.value = "" 
                except ValueError:
                    mesaj_alani_sut.value, mesaj_alani_sut.color = "❌ Sayı giriniz!", "red"
            page.update() 
        page.add(ft.Text("\n"), ft.Text("🥛 SÜT GİRİŞİ", size=24, color="blue", weight="bold"), secim_kutusu, bilgi_alani, litre_kutusu, ft.ElevatedButton("💾 Kaydet", on_click=kaydet_basildi, width=300, height=50, bgcolor="green", color="white"), mesaj_alani_sut, ft.ElevatedButton("⬅️ Ana Menü", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def duyuru_gonder_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        mesaj_kutusu = ft.TextField(label="Duyuru Metnini Yazın", multiline=True, min_lines=3, max_lines=5, width=300)
        mesaj = ft.Text(value="")
        def gonder_basildi(e):
            if mesaj_kutusu.value:
                su_an = datetime.datetime.now()
                duyuru_kayitlari.append({"mesaj": mesaj_kutusu.value, "tarih": su_an.strftime("%d-%m-%Y"), "saat": su_an.strftime("%H:%M")})
                verileri_kaydet() 
                mesaj.value, mesaj.color = "✅ İletildi!", "green"
                mesaj_kutusu.value = "" 
            page.update()
        page.add(ft.Text("\n"), ft.Text("📢 DUYURU GÖNDER", size=24, color="blue", weight="bold"), mesaj_kutusu, ft.ElevatedButton("Yayınla", on_click=gonder_basildi, width=300, bgcolor="green", color="white"), mesaj, ft.ElevatedButton("⬅️ Ana Menü", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def gecmis_aylar_sayfasini_ac(kisi_id, isim, rol):
        page.clean()
        aylar = set([kayit["tarih"][3:] for kayit in sut_kayitlari])
        ay_secim_kutusu = ft.Dropdown(label="Ay Seçin", options=[ft.dropdown.Option(ay) for ay in sorted(aylar, reverse=True)], width=300)
        sonuc_sutunu = ft.Column(spacing=10, width=350)
        def sorgula_basildi(e):
            sonuc_sutunu.controls.clear()
            if ay_secim_kutusu.value:
                toplamlar = {}
                for kayit in sut_kayitlari:
                    if kayit["tarih"][3:] == ay_secim_kutusu.value:
                        k_ismi = kayit["isim"]
                        if k_ismi not in toplamlar: toplamlar[k_ismi] = {"litre": 0, "tutar": 0}
                        toplamlar[k_ismi]["litre"] += kayit["litre"]
                        fiyat = kayit.get("fiyat", VARSAYILAN_LITRE_FIYATI)
                        toplamlar[k_ismi]["tutar"] += (kayit["litre"] * fiyat)
                for i_isim, veri in toplamlar.items():
                    sonuc_sutunu.controls.append(ft.Card(elevation=4, content=ft.Container(padding=10, content=ft.ListTile(leading=ft.Icon(ft.icons.HISTORY, color="purple"), title=ft.Text(i_isim, weight="bold"), subtitle=ft.Text(f"Hakediş: {veri['tutar']:,.2f} TL"), trailing=ft.Text(f"{veri['litre']} L", color="blue", weight="bold")))))
            page.update()
        page.add(ft.Text("\n"), ft.Text("🗓️ GEÇMİŞ AYLAR", size=24, color="blue", weight="bold"), ay_secim_kutusu, ft.ElevatedButton("Sorgula", on_click=sorgula_basildi, width=300, bgcolor="blue", color="white"), sonuc_sutunu, ft.ElevatedButton("⬅️ Ana Menü", on_click=lambda e: toplayici_menuyu_ciz(kisi_id, isim, rol), width=300, color="red"))
        page.update()

    def toplayici_menuyu_ciz(kisi_id, isim, rol):
        page.clean()
        
        butonlar = [
            ft.Text("\n"), 
            profil_bileseni_olustur(kisi_id, isim), 
            ft.Text(f"Hoş Geldin, {isim}", size=24, weight="bold", color="green"),
            ft.ElevatedButton("1. Süt Girişi Yap", width=300, height=50, on_click=lambda e: sut_giris_sayfasini_ac(kisi_id, isim, rol)),
            ft.ElevatedButton("2. Müstahsil Toplamlarını Gör", width=300, height=50, on_click=lambda e: toplamlari_goster_sayfasini_ac(kisi_id, isim, rol)), 
            ft.ElevatedButton("3. Siparişleri Onayla / Reddet", width=300, height=50, on_click=lambda e: siparisleri_goster_sayfasini_ac(kisi_id, isim, rol)), 
            ft.ElevatedButton("4. Duyuru Gönder", width=300, height=50, on_click=lambda e: duyuru_gonder_sayfasini_ac(kisi_id, isim, rol)),
            ft.ElevatedButton("5. Geçmiş Aylar", width=300, height=50, on_click=lambda e: gecmis_aylar_sayfasini_ac(kisi_id, isim, rol))
        ]
        
        if rol == "yonetici":
            butonlar.append(ft.ElevatedButton("6. Yeni Müstahsil Ekle", width=300, height=45, bgcolor="orange", color="white", on_click=lambda e: yeni_mustahsil_ekle_sayfasini_ac(kisi_id, isim, rol)))
            butonlar.append(ft.ElevatedButton("7. Personel Ekle", width=300, height=45, bgcolor="purple", color="white", on_click=lambda e: personel_ekle_sayfasini_ac(kisi_id, isim, rol)))
            butonlar.append(ft.ElevatedButton("8. Kullanıcıları Listele / Sil", width=300, height=45, bgcolor="red", color="white", on_click=lambda e: kullanici_yonetimi_sayfasini_ac(kisi_id, isim, rol)))
            butonlar.append(ft.ElevatedButton("9. Müstahsil Fiyatlandırma", width=300, height=45, bgcolor=ft.colors.TEAL, color="white", icon=ft.icons.MONETIZATION_ON, on_click=lambda e: ozel_fiyat_sayfasini_ac(kisi_id, isim, rol)))

        butonlar.append(ft.Text("\n"))
        butonlar.append(ft.ElevatedButton("Çıkış Yap", width=300, height=50, color="red", on_click=giris_ekranini_ciz))
        
        page.add(*butonlar)
        page.update()

    # =====================================================
    # ANA GİRİŞ EKRANI (LOGİN)
    # =====================================================
    baslik = ft.Text("SÜT TOPLAMA SİSTEMİ", size=30, weight="bold", color="blue")
    kullanici_kutusu = ft.TextField(label="Kullanıcı Adı", width=300)
    sifre_kutusu = ft.TextField(label="Şifre", password=True, can_reveal_password=True, width=300)
    mesaj_alani = ft.Text(value="", size=18)

    def giris_butonuna_basildi(e):
        gir_isim = kullanici_kutusu.value.strip().lower()
        gir_sifre = sifre_kutusu.value.strip()
        
        if gir_isim in kullanicilar and kullanicilar[gir_isim]["sifre"] == gir_sifre:
            kisi = kullanicilar[gir_isim]
            rol = kisi.get("rol", "mustahsil")
            
            if rol in ["yonetici", "personel"]:
                toplayici_menuyu_ciz(gir_isim, kisi["isim"], rol)
            else:
                mustahsil_menuyu_ciz(gir_isim, kisi["isim"]) 
        else:
            mesaj_alani.value, mesaj_alani.color = "❌ Hatalı kullanıcı adı veya şifre!", "red"
            page.update()

    giris_butonu = ft.ElevatedButton(text="GİRİŞ YAP", on_click=giris_butonuna_basildi, width=200, height=50)

    def giris_ekranini_ciz(e=None):
        page.clean()
        kullanici_kutusu.value = sifre_kutusu.value = mesaj_alani.value = ""
        page.add(ft.Text("\n\n"), baslik, kullanici_kutusu, sifre_kutusu, giris_butonu, mesaj_alani)
        page.update()

    giris_ekranini_ciz()


ft.app(target=ana_ekran)
