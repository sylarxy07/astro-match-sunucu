import socket
import threading
import os

# Render.com veya herhangi bir bulut sistemi için otomatik port ayarı
# Portu sistemin verdiği değerden al, bulamazsan 5555'i kullan
PORT = int(os.environ.get("PORT", 5555))
IP = "0.0.0.0" # "Her yerden gelen bağlantıları kabul et" demek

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

def burcun_elementini_bul(burc):
    for element, burclar in ELEMENTLER.items():
        if burc in burclar: return element
    return None

sunucu = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sunucu.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) # Sunucu hızlıca yeniden başlasın diye
sunucu.bind((IP, PORT))
sunucu.listen()

bekleyen_oyuncular = [] 
aktif_odalar = {}       

def eslesme_kontrol(yeni_oyuncu):
    for bekleyen in bekleyen_oyuncular:
        if yeni_oyuncu["mod"] == "FIGHT" and bekleyen["mod"] == "FIGHT":
            if bekleyen["burc"] in ZIT_ESLESME[yeni_oyuncu["burc"]]:
                return bekleyen
        elif yeni_oyuncu["mod"] == "LOVE" and bekleyen["mod"] == "LOVE":
            el1 = burcun_elementini_bul(yeni_oyuncu["burc"])
            el2 = burcun_elementini_bul(bekleyen["burc"])
            if el1 == el2 and yeni_oyuncu["burc"] != bekleyen["burc"]:
                return bekleyen
    return None

def hatti_dinle(baglanti):
    try:
        ilk_mesaj = baglanti.recv(1024).decode('utf-8') 
        if ilk_mesaj.startswith("GIRIS"):
            _, burc, mod = ilk_mesaj.split("|")
            yeni_oyuncu = {"soket": baglanti, "burc": burc, "mod": mod}
            eslesen = eslesme_kontrol(yeni_oyuncu)
            
            if eslesen:
                bekleyen_oyuncular.remove(eslesen)
                aktif_odalar[baglanti] = eslesen["soket"]
                aktif_odalar[eslesen["soket"]] = baglanti
                baglanti.send(f"BASLADI|{eslesen['burc']}".encode('utf-8'))
                eslesen["soket"].send(f"BASLADI|{burc}".encode('utf-8'))
            else:
                bekleyen_oyuncular.append(yeni_oyuncu)
        
        while True:
            mesaj = baglanti.recv(1024).decode('utf-8')
            if not mesaj: break
            if baglanti in aktif_odalar:
                partner = aktif_odalar[baglanti]
                partner.send(mesaj.encode('utf-8'))
    except: pass
    
    # Temizlik
    if baglanti in aktif_odalar:
        partner = aktif_odalar[baglanti]
        try: partner.send("SİSTEM|Rakip ayrıldı.".encode('utf-8'))
        except: pass
        del aktif_odalar[partner]; del aktif_odalar[baglanti]
    bekleyen_oyuncular[:] = [o for o in bekleyen_oyuncular if o.get('soket') != baglanti]
    baglanti.close()

print(f"[ŞEF UYANDI - PORT: {PORT}]")
while True:
    baglanti, adres = sunucu.accept()
    threading.Thread(target=hatti_dinle, args=(baglanti,), daemon=True).start()