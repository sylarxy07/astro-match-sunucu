import asyncio
import websockets
import os

# Render portunu otomatik alır
PORT = int(os.environ.get("PORT", 5555))

bekleyen_oyuncular = []
aktif_odalar = {}

async def hatti_dinle(websocket):
    try:
        # Gelen ilk mesajı bekle
        ilk_mesaj = await websocket.recv()
        
        if ilk_mesaj.startswith("GIRIS"):
            parcalar = ilk_mesaj.split("|")
            if len(parcalar) == 5:
                _, burc, mod, tarih, saat = parcalar
            else:
                _, burc, mod = parcalar
                tarih, saat = "Bilinmiyor", "Bilinmiyor"
            
            yeni_oyuncu = {"soket": websocket, "burc": burc, "mod": mod}
            print(f"[LOBİ] {burc} geldi. Mod: {mod} | Doğum: {tarih}-{saat}")
            
            # Eşleşme Kontrolü
            eslesen = None
            for bekleyen in bekleyen_oyuncular:
                if bekleyen["mod"] == mod:
                    eslesen = bekleyen
                    break
            
            if eslesen:
                bekleyen_oyuncular.remove(eslesen)
                aktif_odalar[websocket] = eslesen["soket"]
                aktif_odalar[eslesen["soket"]] = websocket
                
                await websocket.send(f"BASLADI|{eslesen['burc']}")
                await eslesen["soket"].send(f"BASLADI|{burc}")
                print(f"[EŞLEŞME] {burc} ve {eslesen['burc']} bağlandı!")
            else:
                bekleyen_oyuncular.append(yeni_oyuncu)
                print(f"[BEKLİYOR] {burc} radar ekranında.")
        
        # Sürekli mesaj dinleme döngüsü
        async for mesaj in websocket:
            if websocket in aktif_odalar:
                partner = aktif_odalar[websocket]
                await partner.send(mesaj)
                
    except websockets.exceptions.ConnectionClosed:
        pass
    except Exception as e:
        print(f"Hata: {e}")
    finally:
        # Biri çıkarsa odayı dağıt
        if websocket in aktif_odalar:
            partner = aktif_odalar[websocket]
            try:
                await partner.send("SİSTEM|Rakip lobiden ayrıldı!")
            except:
                pass
            del aktif_odalar[partner]
            del aktif_odalar[websocket]
        
        bekleyen_oyuncular[:] = [o for o in bekleyen_oyuncular if o['soket'] != websocket]

async def main():
    print(f"[ŞEF V4 - VIP KAPISI AKTİF - PORT: {PORT}]")
    async with websockets.serve(hatti_dinle, "0.0.0.0", PORT):
        await asyncio.Future()  # Sonsuza kadar çalış

if __name__ == "__main__":
    asyncio.run(main())
