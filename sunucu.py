import socket
import threading
import os

# Render.com için otomatik port ayarı
PORT = int(os.environ.get("PORT", 5555))
IP = "0.0.0.0"

# --- ASTROLOJİK VERİ TABANI ---
ELEMENTLER = {
    "ATEŞ": ["Koç", "Aslan", "Yay"], "TOPRAK": ["Boğa", "Başak", "Oğlak"],
    "HAVA": ["İkizler", "Terazi", "Kova"], "SU": ["Yengeç", "Akrep", "Balık"]
}

ZIT_ESLESME = {
    "Koç": ["Yengeç", "Oğlak", "Terazi"], "Boğa": ["Aslan", "Kova", "Akrep"],
    "İkizler": ["Başak", "Yay", "Balık"], "Yengeç": ["Koç", "Terazi", "Oğlak"],
    "Aslan": ["Boğa", "Akrep", "Kova"], "Başak": ["İkizler", "Yay", "Balık"],
    "Terazi": ["Yengeç", "Koç", "Oğlak"], "Akrep": ["Boğa", "Aslan", "Kova"],
    "Yay": ["İkizler", "Başak", "Balık"], "Oğlak": ["Koç", "Yengeç", "Terazi"],
    "Kova": ["Boğa", "Aslan", "Akrep"], "Balık": ["İkizler", "Başak", "Yay"]
}

sunucu = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sunucu.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sunucu.bind((IP, PORT))
sunucu.listen()

bekleyen_oyuncular = [] 
aktif_odalar = {}       

def eslesme_kontrol(yeni_oyuncu):
    """Test aşamasında olduğumuz için aynı modu seçenleri anında eşleştirir."""
    for bekleyen in bekleyen_oyuncular:
        if yeni_oyuncu["mod"] == bekleyen["mod"]:
            return bekleyen
    return None

def hatti_dinle(baglanti):
    try:
        ilk_mesaj = baglanti.recv(1024).decode('utf-8') 
        if ilk_mesaj.startswith("GIRIS"):
            # YENİ VERİ SİSTEMİ: Burç, Mod, Tarih ve Saat bilgisi alınıyor
            parcalar = ilk_mesaj.split("|")
            
            # Eğer eski sürümden bağlanan olursa çökmemesi için güvenlik önlemi
            if len(parcalar) == 5:
                _, burc, mod, tarih, saat = parcalar
            else:
                _, burc, mod = parcalar
                tarih, saat = "Belirtilmedi", "Belirtilmedi"

            yeni_oyuncu = {"soket": baglanti, "burc": burc, "mod": mod, "tarih": tarih, "saat": saat}
            print(f"[LOBİ GİRİŞİ] {burc} ({mod} Modu) kapıya geldi. [Doğum: {tarih} - {saat}]")
            
            eslesen = eslesme_kontrol(yeni_oyuncu)
            
            if eslesen: 
                bekleyen_oyuncular.remove(eslesen)
                aktif_odalar[baglanti] = eslesen["soket"]
                aktif_odalar[eslesen["soket"]] = baglanti
                
                baglanti.send(f"BASLADI|{eslesen['burc']}".encode('utf-8'))
                eslesen["soket"].send(f"BASLADI|{burc}".encode('utf-8'))
                print(f"[EŞLEŞME BAŞARILI] {burc} <---> {eslesen['burc']} Odaya alındı!")
            else: 
                bekleyen_oyuncular.append(yeni_oyuncu)
                print(f"[BEKLİYOR] {burc} bekleme salonuna alındı.")

        # Eşleşenlerin mesajlaşma döngüsü
        while True:
            mesaj = baglanti.recv(1024).decode('utf-8')
            if not mesaj: break
            if baglanti in aktif_odalar:
                partner = aktif_odalar[baglanti]
                partner.send(mesaj.encode('utf-8'))
    except:
        pass

    # Temizlik işlemleri
    if baglanti in aktif_odalar:
        partner = aktif_odalar[baglanti]
        try: partner.send("SİSTEM|Rakip lobiden ayrıldı!".encode('utf-8'))
        except: pass
        del aktif_odalar[partner]
        del aktif_odalar[baglanti]
    
    bekleyen_oyuncular[:] = [o for o in bekleyen_oyuncular if o.get('soket') != baglanti]
    baglanti.close()

print(f"[ŞEF V3 UYANDI - KİMLİK KARTI DESTEĞİ AKTİF - PORT: {PORT}]")
while True:
    baglanti, adres = sunucu.accept()
    threading.Thread(target=hatti_dinle, args=(baglanti,), daemon=True).start()
