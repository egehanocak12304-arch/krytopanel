# Render'da "gunicorn app:app" komutu bu dosyayı (çalışma dizininde bulunduğu için) otomatik okur;
# Render panelinde Start Command değiştirmeye gerek yoktur.
workers = 1   # TEK işçi: bellek-içi cache'ler (fiyat, grafik, geri çekilme durumu) paylaşılır.
              # Çoklu işçi her birinin ayrı cache'i olacağı için CoinGecko kredisini katlardı.
threads = 4   # aynı anda 4 istek: biri dış API'yi beklerken diğer ziyaretçiler bloklanmaz
              # (workers=1 + threads>1 olduğunda Gunicorn otomatik "gthread" işçisini kullanır).
timeout = 60
keepalive = 5