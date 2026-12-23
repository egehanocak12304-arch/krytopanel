# Rehber (içerik) sayfaları. Yeni yazı eklemek için GUIDES listesine bir sözlük eklemek yeterlidir.
# body: HTML (bölüm başlıkları <h2 id="..."> olmalı; içindekiler listesi bunlardan otomatik üretilir)
# faq: [(soru, cevap)] -> sayfada gösterilir ve FAQPage şemasına dönüşür
# Tarihler ISO biçiminde (YYYY-MM-DD); içeriği güncellediğinizde 'updated' değerini de güncelleyin.

GUIDES = [
    {
        'slug': 'dca-nedir',
        'title': 'DCA Nedir? Dolar Maliyet Ortalaması Nasıl Çalışır?',
        'description': 'DCA (dolar maliyet ortalaması) nedir, ortalama maliyet nasıl hesaplanır, avantajları ve riskleri nelerdir? Örnek hesap ve DCA hesaplayıcı ile adım adım rehber.',
        'published': '2026-12-01',
        'updated': '2026-12-01',
        'tool': {'url': '/tr/dca', 'label': 'DCA Hesaplayıcıyı Aç', 'text': 'Kendi alımlarınızın ortalama maliyetini ve güncel fiyata göre net kâr/zararını saniyeler içinde hesaplayın.'},
        'related': ['kripto-para-nedir', 'bitcoin-nedir'],
        'body': r"""
<p class="lead">Kripto para fiyatları kısa sürede sert hareket edebildiği için "ne zaman almalıyım?" sorusu çoğu kişiyi tereddütte bırakır. DCA (Dollar-Cost Averaging, yani dolar maliyet ortalaması), doğru anı tahmin etmeye çalışmak yerine belirli aralıklarla aynı tutarı yatırmayı öneren bir yöntemdir. Bu rehberde DCA'nın nasıl çalıştığını, ortalama maliyetin nasıl hesaplandığını ve sınırlarını örnek bir hesapla anlatıyoruz.</p>

<h2 id="tanim">DCA nedir?</h2>
<p>DCA, bir varlığı tek seferde almak yerine, fiyattan bağımsız olarak düzenli aralıklarla (örneğin her hafta ya da her ay) aynı tutarla satın alma stratejisidir. Fiyat düştüğünde aynı tutarla daha fazla birim, yükseldiğinde daha az birim alırsınız. Zamanla ortalama alış maliyetiniz, yatırım yaptığınız dönemdeki fiyat dalgalanmalarına göre şekillenir.</p>
<p>Yöntem kripto paralara özgü değildir; hisse senedi, yatırım fonu ve altın gibi varlıklarda da uzun süredir kullanılır. Kripto paralarda fiyat dalgalanması yüksek olduğu için sık gündeme gelir.</p>

<h2 id="hesaplama">Ortalama maliyet nasıl hesaplanır?</h2>
<p>Formül basittir:</p>
<p class="formula"><strong>Ortalama maliyet = Toplam yatırılan tutar ÷ Toplam alınan miktar</strong></p>
<p>Aşağıdaki hayali örnekte her ay 100 dolarlık alım yapıldığını ve fiyatın dalgalandığını varsayalım. Rakamlar yalnızca anlatım içindir, gerçek bir fiyatı yansıtmaz.</p>
<div class="table-wrap">
<table class="guide-table">
<thead><tr><th>Ay</th><th>Yatırılan tutar ($)</th><th>Alış fiyatı ($)</th><th>Alınan miktar</th></tr></thead>
<tbody>
<tr><td>1. ay</td><td>100</td><td>50</td><td>2,0000</td></tr>
<tr><td>2. ay</td><td>100</td><td>40</td><td>2,5000</td></tr>
<tr><td>3. ay</td><td>100</td><td>80</td><td>1,2500</td></tr>
<tr><td>4. ay</td><td>100</td><td>60</td><td>1,6667</td></tr>
<tr><td><strong>Toplam</strong></td><td><strong>400</strong></td><td>-</td><td><strong>7,4167</strong></td></tr>
</tbody>
</table>
</div>
<p>Toplam 400 dolar yatırıldı ve 7,4167 birim alındı. Ortalama maliyet 400 ÷ 7,4167 ≈ <strong>53,93 dolar</strong> olur. Dört alım fiyatının basit ortalaması ise 57,50 dolardır. Aradaki fark, fiyat düşükken aynı tutarla daha fazla birim aldığınız için ortalama maliyetin basit ortalamanın altında kalmasından gelir.</p>

<h2 id="avantajlar">DCA'nın avantajları</h2>
<ul>
<li><strong>Zamanlama baskısını azaltır:</strong> Tek bir "doğru an"ı yakalamaya çalışmazsınız; kararı baştan bir plana bağlarsınız.</li>
<li><strong>Disiplin sağlar:</strong> Plan önceden belirlendiği için ani fiyat hareketlerinde duygusal karar verme ihtimali azalır.</li>
<li><strong>Küçük tutarlarla başlamaya izin verir:</strong> Büyük bir sermaye biriktirmeniz gerekmez.</li>
</ul>

<h2 id="sinirlar">Sınırları ve riskleri</h2>
<ul>
<li><strong>Kâr garantisi vermez:</strong> DCA fiyat riskini ortadan kaldırmaz. Varlık uzun süre değer kaybederse düzenli alım yapmak da zarara yol açar.</li>
<li><strong>Sürekli yükselen piyasada geride kalabilir:</strong> Fiyat istikrarlı biçimde yükseliyorsa, ilk günden tek seferde alım genellikle daha düşük ortalama maliyet sağlar. Fiyatın nasıl gideceğini önceden bilmek ise mümkün değildir.</li>
<li><strong>İşlem ücretleri:</strong> Çok sık ve çok küçük alımlarda komisyonlar toplam maliyet içinde ağırlık kazanabilir.</li>
<li><strong>Varlık seçimi yine sizin kararınızdır:</strong> DCA hangi varlığı alacağınızı seçmez; zayıf bir varlığa uygulanan düzenli alım, zayıf bir seçimi telafi etmez.</li>
</ul>

<h2 id="karsilastirma">DCA mi, tek seferde alım mı?</h2>
<p>İki yöntemden hangisinin daha iyi sonuç verdiği, önceden bilinemeyen fiyat yoluna bağlıdır. Aynı 400 dolarlık bütçeyle iki hayali senaryoya bakalım: biri sürekli yükselen, diğeri önce düşüp sonra toparlanan bir piyasa. DCA'da bütçe dört aya bölünür (ayda 100 dolar); tek seferde alımda ise 400 dolar ilk ay yatırılır. Dört ayın sonunda fiyat her iki senaryoda da 80 dolardır.</p>
<div class="table-wrap">
<table class="guide-table">
<thead><tr><th>Senaryo</th><th>Aylık fiyatlar ($)</th><th>DCA ort. maliyet ($)</th><th>DCA son değer ($)</th><th>Tek seferde ort. maliyet ($)</th><th>Tek seferde son değer ($)</th></tr></thead>
<tbody>
<tr><td>A: sürekli yükselen</td><td>50 · 60 · 70 · 80</td><td>63,04</td><td>507,62</td><td>50,00</td><td>640,00</td></tr>
<tr><td>B: önce düşen</td><td>100 · 60 · 40 · 80</td><td>62,34</td><td>513,33</td><td>100,00</td><td>320,00</td></tr>
</tbody>
</table>
</div>
<p>Yükselen senaryoda tek seferde alım açık farkla öndedir. Önce düşen senaryoda ise DCA, ilk ay pahalıya yapılan tek seferlik alımın ağır zararını yumuşatır. Hangi senaryonun yaşanacağı önceden bilinemediği için DCA, "yanlış zamanda hepsini almak" riskini azaltan bir yöntem olarak görülür; her koşulda en iyi sonucu veren yöntem olarak değil.</p>

<h2 id="plan">DCA planı yaparken dikkat edilecekler</h2>
<ul>
<li><strong>Bütçeyi baştan belirleyin:</strong> Her dönem ayıracağınız tutar, düzenli olarak ödeyebileceğiniz ve kaybetmeyi göze alabileceğiniz bir miktar olmalıdır.</li>
<li><strong>Sıklığı ve komisyonu birlikte düşünün:</strong> Her alımda sabit bir ücret ödüyorsanız, çok küçük tutarlarla çok sık alım yapmak maliyeti artırır.</li>
<li><strong>Kayıt tutun:</strong> Her alımın tarihini, tutarını ve fiyatını not edin. Ortalama maliyeti hesaplamak ve ileride beyan gibi konularda kayıt gerekebilir; vergi konusunda güncel mevzuatı resmî kaynaklardan kontrol edin.</li>
<li><strong>Planı zaman zaman gözden geçirin:</strong> Bütçeniz ve risk toleransınız değişebilir. Plana körü körüne bağlı kalmak yerine düzenli aralıklarla "bu hâlâ bana uyuyor mu?" diye sorun.</li>
</ul>

<h2 id="hesaplayici">KryptoPanel DCA Hesaplayıcı ile hesaplama</h2>
<ol>
<li><a href="/tr/dca">DCA Hesaplayıcı</a> sayfasını açın ve kripto parayı seçin.</li>
<li>Her alımınız için "Yatırılan Tutar" ve "Alış Fiyatı" alanlarını doldurun. Yeni bir alım eklemek için "+ Yeni Alım Satım Ekle" düğmesine basın.</li>
<li>Sayfa toplam yatırımı, ortalama maliyetinizi ve güncel fiyata göre net kâr/zararı otomatik hesaplar.</li>
</ol>
<p>Hesaplayıcı komisyon, vergi ve kayma (slippage) gibi gerçek işlem maliyetlerini hesaba katmaz; sonuçlar tahmindir.</p>
""",
        'faq': [
            ('DCA ne sıklıkla yapılmalı?', 'Herkes için geçerli tek bir doğru sıklık yoktur. Haftalık ya da aylık gibi seçenekler yaygındır; önemli olan sıklığın bütçenize uyması ve planın sürdürülebilir olmasıdır. Sıklık seçimi tek başına sonucu garanti etmez.'),
            ('DCA zarar etmeyi önler mi?', 'Hayır. DCA zamanlama riskini yumuşatır, ancak varlığın fiyat riskini ortadan kaldırmaz.'),
            ('DCA sadece kripto parada mı kullanılır?', 'Hayır. Hisse senedi, yatırım fonu ve altın gibi birçok varlıkta kullanılan genel bir yöntemdir.'),
        ],
    },
    {
        'slug': 'kripto-para-nedir',
        'title': 'Kripto Para Nedir? Yeni Başlayanlar İçin Temel Rehber',
        'description': 'Kripto para nedir, blokzincir nasıl çalışır, nasıl saklanır ve hangi riskleri taşır? Yeni başlayanlar için sade ve tarafsız bir rehber.',
        'published': '2026-12-01',
        'updated': '2026-12-01',
        'tool': {'url': '/tr/markets', 'label': 'Canlı Piyasaları Gör', 'text': 'En popüler 15 kripto paranın güncel dolar ve TL fiyatlarını, 24 saatlik değişimlerini tek tabloda inceleyin.'},
        'related': ['bitcoin-nedir', 'dca-nedir'],
        'body': r"""
<p class="lead">Kripto para, bankalar gibi merkezî bir aracıya dayanmadan, kriptografi ile korunan ve internet üzerinden aktarılabilen dijital bir varlık türüdür. Bu rehber temel kavramları sade bir dille ve abartıdan uzak biçimde ele alıyor. Yatırım tavsiyesi içermez.</p>

<h2 id="tanim">Kripto para nedir?</h2>
<p>Kripto paralar yalnızca dijital kayıt olarak vardır; fiziksel karşılıkları yoktur. Sahiplik, "kimin ne kadarına sahip olduğu" bilgisinin ağdaki ortak bir kayıt defterinde tutulmasıyla belirlenir. Kayıtların doğruluğu kriptografik yöntemlerle ve ağ katılımcılarının uzlaşısıyla sağlanır. Çoğu kripto para, herhangi bir devletin ya da merkez bankasının garantisi altında değildir.</p>

<h2 id="blokzincir">Blokzincir nasıl çalışır?</h2>
<p>Blokzincir (blockchain), işlemlerin bloklar halinde kaydedildiği ve bu blokların birbirine zincir gibi bağlandığı bir kayıt defteridir. Aynı defterin kopyası ağdaki çok sayıda bilgisayarda (düğümde) tutulur. Yeni bir işlem, ağın kuralları çerçevesinde doğrulandıktan sonra deftere eklenir. Sonraki bloklara bağlı olduğu için eski kayıtları değiştirmek çok zordur.</p>
<p>Doğrulama yöntemleri ağdan ağa değişir. En bilinen ikisi "iş kanıtı" (proof of work) ve "hisse kanıtı" (proof of stake) yöntemleridir.</p>

<h2 id="turler">Coin, token ve stablecoin</h2>
<ul>
<li><strong>Coin:</strong> Kendi blokzincirine sahip kripto paralardır (örneğin Bitcoin ve Ether).</li>
<li><strong>Token:</strong> Başka bir blokzincirin üzerinde çıkarılan dijital varlıklardır.</li>
<li><strong>Stablecoin:</strong> Değeri genellikle dolar gibi bir varlığa bağlı tutulmaya çalışılan kripto paralardır. Bağın nasıl korunduğu projeden projeye değişir ve her zaman risksiz değildir.</li>
</ul>

<h2 id="fiyat">Fiyat nasıl oluşur?</h2>
<p>Kripto para fiyatları borsalarda alıcı ve satıcı emirlerinin eşleşmesiyle oluşur; belirleyici olan arz ve talep dengesidir. Aynı varlığın fiyatı borsadan borsaya küçük farklılıklar gösterebilir. <strong>Piyasa değeri</strong>, fiyatın dolaşımdaki arzla çarpımıdır; varlıkların büyüklüğünü karşılaştırmak için kullanılır, "gerçek değeri" göstermez. Güncel fiyatları <a href="/tr/markets">Piyasalar</a> sayfasında görebilirsiniz.</p>

<h2 id="saklama">Nasıl saklanır?</h2>
<p>İki yaygın yol vardır:</p>
<ul>
<li><strong>Borsa hesabı:</strong> Varlıklar borsanın sisteminde tutulur, hesabınıza şifrenizle erişirsiniz. Kullanımı kolaydır; erişim ve güvenlik büyük ölçüde platforma bağlıdır.</li>
<li><strong>Kişisel cüzdan:</strong> Varlıklara erişimi kontrol eden özel anahtar sizdedir. Kontrol tamamen sizdedir; ama özel anahtarı kaybederseniz erişimi geri kazanamazsınız, başkasıyla paylaşırsanız varlıklarınız ele geçirilebilir.</li>
</ul>

<h2 id="alim-satim">Kripto para nasıl alınıp satılır?</h2>
<p>Kripto paralar çoğunlukla kripto varlık borsalarında alınıp satılır. Genel akış şöyledir: platformda hesap açılır, kimlik doğrulaması (KYC) yapılır, banka transferi gibi bir yöntemle para yatırılır ve emir verilir. İki temel emir türü vardır: <strong>piyasa emri</strong> o anki fiyattan hemen alım ya da satım yapar; <strong>limit emri</strong> ise sizin belirlediğiniz fiyata gelindiğinde gerçekleşir.</p>
<p>Alım satımda komisyon ve alış ile satış fiyatı arasındaki fark (spread) maliyet oluşturur. Borsalar farklı ücret tarifeleri uygular, bu yüzden kullanmadan önce ücretleri karşılaştırmak mantıklıdır. Türkiye'de hizmet veren bir platformun SPK düzenlemelerine tabi olup olmadığını da kullanmadan önce kontrol etmeniz önerilir.</p>

<h2 id="guvenlik">Temel güvenlik kontrol listesi</h2>
<ul>
<li>Hesaplarınızda iki adımlı doğrulamayı (2FA) açın ve her hizmette farklı, güçlü bir şifre kullanın.</li>
<li>Giriş yaptığınız sitenin adresini dikkatle kontrol edin; sahte siteler gerçeklerine çok benzer.</li>
<li>Özel anahtarınızı ve kurtarma ifadenizi (seed phrase) kimseyle paylaşmayın; gerçek destek ekipleri bunları asla istemez.</li>
<li>"Garanti getiri", "risksiz kazanç" ya da sizi acele ettiren teklifleri güvenilmez kabul edin.</li>
<li>İlk kez gönderim yaparken önce küçük bir tutarla deneme işlemi yapın.</li>
</ul>

<h2 id="riskler">Başlıca riskler</h2>
<ul>
<li><strong>Fiyat oynaklığı:</strong> Değer kısa sürede çok düşebilir ve yatırdığınız paranın bir kısmını ya da tamamını kaybedebilirsiniz.</li>
<li><strong>Güvenlik ve dolandırıcılık:</strong> Sahte siteler, kimlik avı ve gerçek dışı getiri vaatleri yaygındır.</li>
<li><strong>Düzenleme belirsizliği:</strong> Kurallar ülkeden ülkeye farklıdır ve zamanla değişebilir.</li>
<li><strong>Likidite:</strong> Küçük projelerde istediğiniz fiyattan satış yapmak zor olabilir.</li>
<li><strong>Proje riski:</strong> Bazı projeler başarısız olur ya da kapanır.</li>
</ul>
<p>Genel bir risk yönetimi ilkesi olarak, kaybetmeyi göze alamayacağınız parayı riske atmamak gerekir. Bu sayfa ve sitedeki tüm içerikler bilgilendirme amaçlıdır.</p>

<h2 id="turkiye">Türkiye'de durum</h2>
<p>Türkiye'de kripto varlık hizmet sağlayıcılarının faaliyetleri Sermaye Piyasası Kurulu (SPK) düzenlemelerine tabidir. Türkiye Cumhuriyet Merkez Bankası da 2021'de kripto varlıkların ödemelerde doğrudan veya dolaylı olarak kullanılmasını yasaklamıştır. Mevzuat değişebildiği için güncel durumu SPK ve Merkez Bankası'nın resmî sitelerinden kontrol edin; bu sayfa hukuki ya da mali danışmanlık değildir.</p>

<h2 id="araclar">Takip ve hesaplama araçları</h2>
<ul>
<li><a href="/tr/markets">Piyasalar:</a> güncel fiyatlar ve 24 saatlik değişimler</li>
<li><a href="/tr/converter">Dönüştürücü:</a> kripto paraları dolar ya da TL'ye çevirme</li>
<li><a href="/tr/dca">DCA Hesaplayıcı:</a> düzenli alımların ortalama maliyeti</li>
</ul>
""",
        'faq': [
            ('Kripto para yasal mı?', "Türkiye'de kripto varlıkların alım satımı ve saklanması yasaklanmamıştır; bu hizmetler SPK düzenlemelerine tabidir. Ödemelerde kullanımı ise Merkez Bankası düzenlemesiyle yasaktır. Mevzuat güncellenebildiği için resmî kaynakları kontrol edin."),
            ('Kripto para güvenli midir?', 'Güvenlik tek bir cevabı olan bir kavram değildir. Blokzincirin kendisi güçlü kriptografiye dayanır, ancak kullanıcı hataları, sahte siteler ve dolandırıcılık nedeniyle kayıplar yaşanır. Fiyat riski ise ayrı bir risktir.'),
            ('Blokzincir ile kripto para aynı şey midir?', 'Hayır. Blokzincir bir kayıt tutma teknolojisidir; kripto paralar bu teknolojinin en bilinen kullanım alanlarından biridir.'),
        ],
    },
    {
        'slug': 'bitcoin-nedir',
        'title': 'Bitcoin Nedir? Nasıl Çalışır ve Halving Ne Anlama Gelir?',
        'description': 'Bitcoin nedir, madencilik ve blokzincir nasıl çalışır, 21 milyon sınırı ve halving ne anlama gelir? Bitcoin hakkında temel bilgiler tek sayfada.',
        'published': '2026-12-01',
        'updated': '2026-12-01',
        'tool': {'url': '/tr/converter', 'label': 'BTC/TL Dönüştürücüyü Aç', 'text': 'Bitcoin miktarını güncel kurla dolara ya da TL\'ye saniyeler içinde çevirin.'},
        'related': ['kripto-para-nedir', 'dca-nedir'],
        'body': r"""
<p class="lead">Bitcoin, 2009'da çalışmaya başlayan ve tek bir kurumun denetiminde olmayan, ilk ve en bilinen kripto paradır. Bu rehberde Bitcoin'in nasıl çalıştığını, 21 milyon sınırını, halving olayını ve başlıca risklerini sade bir dille anlatıyoruz. Fiyat tahmini ya da yatırım tavsiyesi içermez.</p>

<h2 id="tanim">Bitcoin nedir?</h2>
<p>Bitcoin'in tasarımı, "Satoshi Nakamoto" takma adıyla Ekim 2008'de yayımlanan bir teknik belgeye (white paper) dayanır. Ağ, 3 Ocak 2009'da ilk blok olan "genesis block" ile çalışmaya başlamıştır. Satoshi Nakamoto'nun gerçek kimliği bilinmemektedir. Bitcoin'in kaynak kodu açıktır ve ağı yöneten tek bir şirket yoktur.</p>

<h2 id="calisma">Bitcoin nasıl çalışır?</h2>
<p>Bitcoin işlemleri, blok adı verilen paketler halinde kaydedilir ve yaklaşık her 10 dakikada bir yeni blok eklenir. Ağdaki bilgisayarlar (düğümler) kuralların uygulanıp uygulanmadığını denetler. Madenciler, yeni bloğu zincire ekleme hakkını kazanmak için güçlü hesaplamalar yapar; bu yönteme "iş kanıtı" (proof of work) denir. Bloğu ilk bulan madenci, o blokta yeni çıkarılan bitcoinleri ve işlem ücretlerini ödül olarak alır.</p>
<p>Madencilik zorluğu yaklaşık iki haftada bir (her 2.016 blokta) ayarlanır; böylece blok süresi ortalama 10 dakikada tutulmaya çalışılır.</p>

<h2 id="islem">Bir Bitcoin işlemi adım adım nasıl gerçekleşir?</h2>
<ol>
<li><strong>İmzalama:</strong> Gönderen, işlemi özel anahtarıyla dijital olarak imzalar; bu imza, işlemin gerçekten hesabın sahibinden geldiğini kanıtlar.</li>
<li><strong>Yayınlama:</strong> İşlem ağa gönderilir ve düğümler kurallara uyup uymadığını kontrol eder.</li>
<li><strong>Bekleme havuzu:</strong> Doğrulanan işlem, henüz bir bloğa girmemiş işlemlerin beklediği havuza (mempool) düşer. Ücreti yüksek işlemler genellikle daha önce seçilir.</li>
<li><strong>Bloğa eklenme:</strong> Bir madenci işlemi yeni bir bloğa dahil eder ve blok zincire eklenir. Bu, işlemin ilk onayıdır.</li>
<li><strong>Onaylar:</strong> Üzerine her yeni blok eklendiğinde onay sayısı artar ve işlemin geri alınması giderek zorlaşır.</li>
</ol>

<h2 id="arz">21 milyon sınırı ve satoshi</h2>
<p>Bitcoin'in toplam arzı 21 milyon ile sınırlıdır ve bu sınır protokol kurallarında yazılıdır. En küçük birimi <strong>satoshi</strong>'dir (1 BTC = 100 milyon satoshi); bu yüzden bir bitcoin'in kesirleri alınıp gönderilebilir. Bitcoin'lerin yüzde 90'ından fazlası çıkarılmıştır; kalan kısmın tahminen 2140 civarına kadar yavaş yavaş çıkarılması beklenir.</p>

<h2 id="halving">Halving nedir?</h2>
<p>Madencilere verilen blok ödülü, her 210.000 blokta bir (yaklaşık dört yılda bir) yarıya iner. Bu olaya <strong>halving</strong> denir. Ödülün zaman içindeki seyri şöyledir:</p>
<div class="table-wrap">
<table class="guide-table">
<thead><tr><th>Dönem</th><th>Blok ödülü</th></tr></thead>
<tbody>
<tr><td>Ocak 2009</td><td>50 BTC</td></tr>
<tr><td>Kasım 2012</td><td>25 BTC</td></tr>
<tr><td>Temmuz 2016</td><td>12,5 BTC</td></tr>
<tr><td>Mayıs 2020</td><td>6,25 BTC</td></tr>
<tr><td>Nisan 2024</td><td>3,125 BTC</td></tr>
</tbody>
</table>
</div>
<p>Bir sonraki halving'in tahminen 2028 civarında gerçekleşmesi ve ödülün 1,5625 BTC'ye inmesi beklenir. Halving, yeni bitcoin çıkış hızını azaltır; fiyatı belirleyen ya da garanti eden bir mekanizma değildir. Geçmiş dönemlerdeki fiyat hareketleri gelecek için bir vaat taşımaz.</p>

<h2 id="kilometre-taslari">Bitcoin'in tarihinden kilometre taşları</h2>
<ul>
<li><strong>2008:</strong> Bitcoin'in tasarımını anlatan teknik belge (white paper) yayımlandı.</li>
<li><strong>2009:</strong> Ağ, ilk blok olan genesis block ile çalışmaya başladı.</li>
<li><strong>2010:</strong> Bitcoin'le yapılan ve sıkça anılan ilk alışverişlerden biri gerçekleşti: 10.000 BTC karşılığında iki pizza satın alındı. Bu olay her yıl 22 Mayıs'ta "Bitcoin Pizza Day" olarak anılır.</li>
<li><strong>2012, 2016, 2020 ve 2024:</strong> Dört halving gerçekleşti (yukarıdaki tabloya bakın).</li>
<li><strong>Ocak 2024:</strong> ABD'de spot Bitcoin borsa yatırım fonları (ETF) işlem görmeye başladı.</li>
</ul>

<h2 id="cuzdan">Cüzdan, özel anahtar ve işlem ücreti</h2>
<p>Bitcoin bir "cüzdanda" saklanıyor gibi anlatılsa da asıl önemli olan, zincirdeki kayıt üzerinde harcama hakkını kontrol eden <strong>özel anahtardır</strong>. Özel anahtarını kaybeden kişi erişimini kaybeder; anahtarı başkasıyla paylaşan kişi varlıklarını riske atar. Gönderimlerde madencilere bir işlem ücreti ödenir ve ücret ağın yoğunluğuna göre değişir. Bir işlem genellikle birkaç blok onay aldığında kesinleşmiş sayılır.</p>

<h2 id="riskler">Eleştiriler ve riskler</h2>
<ul>
<li><strong>Fiyat oynaklığı:</strong> Bitcoin fiyatı kısa sürede sert değişebilir ve yatırılan paranın bir kısmı ya da tamamı kaybedilebilir.</li>
<li><strong>Enerji tüketimi:</strong> Madencilik yüksek miktarda elektrik kullanır. Bunun ne kadarının yenilenebilir kaynaklardan geldiği ve nasıl ölçülmesi gerektiği tartışmalıdır.</li>
<li><strong>Saklama ve dolandırıcılık riskleri:</strong> Özel anahtarın kaybı, sahte siteler ve kimlik avı kayıplara yol açabilir.</li>
<li><strong>Düzenleme:</strong> Kurallar ülkeden ülkeye farklıdır ve zamanla değişebilir.</li>
</ul>

<h2 id="takip">Bitcoin'i nasıl takip edebilirsiniz?</h2>
<ul>
<li><a href="/tr/markets">Piyasalar</a> sayfasında Bitcoin'in güncel dolar ve TL fiyatını görebilirsiniz.</li>
<li><a href="/tr/converter">Dönüştürücü</a> ile Bitcoin miktarını dolar ya da TL'ye çevirebilirsiniz.</li>
<li><a href="/tr/dca">DCA Hesaplayıcı</a> ile düzenli alımların ortalama maliyetini hesaplayabilirsiniz.</li>
</ul>
""",
        'faq': [
            ("Bitcoin'i kim yarattı?", "Bitcoin'i Satoshi Nakamoto takma adıyla yayın yapan kişi ya da kişiler tasarladı; gerçek kimlik bilinmiyor."),
            ("Bitcoin'in tamamı çıkarıldı mı?", "Hayır. Yüzde 90'ından fazlası çıkarıldı; kalan kısmın tahminen 2140 civarına kadar yavaş yavaş çıkarılması bekleniyor."),
            ("Bitcoin ile blokzincir aynı şey midir?", "Hayır. Blokzincir, Bitcoin'in kullandığı kayıt teknolojisidir; Bitcoin ise bu teknoloji üzerinde çalışan bir kripto paradır."),
            ("Bitcoin satın almak için 1 BTC'ye sahip olmak gerekir mi?", "Hayır. Bitcoin 100 milyon satoshiye bölünebildiği için küçük kesirler de alınıp gönderilebilir."),
        ],
    },
    {
        'slug': 'kripto-kar-zarar-hesaplama',
        'title': 'Kripto Kâr Zarar Hesaplama Nasıl Yapılır? Formül, Yüzde (ROI) ve Örnekler',
        'description': 'Bitcoin ve altcoin alım-satımında net kâr/zarar (PnL) ve yüzde getiri (ROI) nasıl hesaplanır? Komisyon etkisi, ortalama maliyet ve pratik örnekler.',
        'published': '2026-12-24',
        'updated': '2026-12-24',
        'related': ['dca-nedir', 'bitcoin-dominansi-ve-korku-endeksi'],
        'tool': {
            'text': 'Birden fazla fiyattan yaptığınız alımların ortalama maliyetini ve canlı kâr/zararını hesaplayın.',
            'label': 'DCA & Kâr Hesaplayıcıyı Aç',
            'url': '/tr/dca',
        },
        'body': """
<p class="lead">Kripto para yatırımlarında gerçek kazancı ya da kaybı görmek için yalnızca fiyata bakmak yetmez; <strong>toplam maliyet</strong>, <strong>eldeki coin adedi</strong> ve <strong>yüzde getiri (ROI)</strong> birlikte hesaplanmalıdır.</p>

<h2 id="kar-zarar-formulu">Kripto kâr zarar (PnL) formülü</h2>
<div class="formula">Net Kâr / Zarar = (Güncel Fiyat − Ortalama Alış Fiyatı) × Coin Miktarı</div>
<p>Yüzde getiri (ROI) ise net kârın toplam yatırılan tutara bölünmesiyle bulunur:</p>
<div class="formula">ROI (%) = (Net Kâr / Toplam Yatırım) × 100</div>

<h2 id="ornek-hesaplama">Örnek Bitcoin kâr hesaplaması</h2>
<p>Örneğin <a href="/tr/coin/bitcoin">Bitcoin (BTC)</a> fiyatı 60.000$ iken 1.200$ tutarında alım yaptığınızda elinizde <strong>0,02 BTC</strong> olur. Fiyat 75.000$'a çıktığında güncel değer 1.500$, net kâr <strong>+300$</strong> ve ROI <strong>+%25</strong> olur.</p>

<h2 id="parcali-alim">Farklı fiyatlardan alım yaptıysanız</h2>
<p>Tek sefer yerine birkaç farklı fiyattan alım yaptıysanız önce ağırlıklı ortalama maliyetinizi bulmanız gerekir. <a href="/tr/dca">DCA Hesaplayıcı</a> bu hesabı canlı piyasa fiyatıyla otomatik yapar; anlık USD/TRY karşılıkları için <a href="/tr/converter">Kripto Dönüştürücü</a> aracını kullanabilirsiniz.</p>
""",
        'faq': [
            ("Kriptoda PnL ne demektir?", "PnL (Profit and Loss), bir pozisyondaki net kâr veya zarar tutarını ifade eder. Satış yapılmadıysa 'gerçekleşmemiş (unrealized) PnL' olarak adlandırılır."),
            ("Borsa komisyonları kâr hesabını nasıl etkiler?", "Alış ve satışta ödenen yüzde komisyonlar (genellikle %0,1–%0,2) toplam maliyete eklenmeli ve net kârdan düşülmelidir."),
            ("TRY bazında kâr hesaplarken neye dikkat edilmeli?", "Kripto paralar küresel olarak USD bazında fiyatlandığı için TL bazlı getiri hem coin fiyatından hem de USD/TRY kur hareketinden etkilenir."),
        ],
    },
    {
        'slug': 'bitcoin-dominansi-ve-korku-endeksi',
        'title': 'Bitcoin Dominansı (BTC.D) ve Korku-Açgözlülük Endeksi Nedir? Nasıl Yorumlanır?',
        'description': 'Bitcoin dominansı neden yükselir veya düşer? Korku ve Açgözlülük Endeksi (Fear & Greed) 0–100 aralığında piyasa psikolojisini nasıl ölçer?',
        'published': '2026-12-24',
        'updated': '2026-12-24',
        'related': ['bitcoin-nedir', 'kripto-kar-zarar-hesaplama'],
        'tool': {
            'text': 'Canlı Fear & Greed göstergesini ve BTC/ETH dominans dağılımını ana panelde inceleyin.',
            'label': 'Canlı Piyasa Özeti',
            'url': '/tr/',
        },
        'body': """
<p class="lead">Kripto piyasasının genel yönünü anlamak için tek bir coin grafiğine bakmak yerine <strong>Bitcoin Dominansı (BTC.D)</strong> ve <strong>Korku &amp; Açgözlülük Endeksi</strong> gibi makro göstergeleri birlikte okumak daha sağlıklı bir resim sunar.</p>

<h2 id="btc-dominansi">Bitcoin Dominansı (BTC.D) nedir?</h2>
<div class="formula">BTC Dominansı (%) = (Bitcoin Piyasa Değeri ÷ Toplam Kripto Piyasa Değeri) × 100</div>
<p>Dominans yükselirken sermaye genellikle altcoinlerden çıkıp <a href="/tr/coin/bitcoin">Bitcoin</a>'e yönelir. Dominans düşerken ve toplam hacim artarken <a href="/tr/coin/ethereum">Ethereum</a> ve büyük altcoinlerde göreceli güçlenme görülebilir.</p>

<h2 id="korku-endeksi">Korku ve Açgözlülük Endeksi nasıl okunur?</h2>
<ul>
<li><strong>0 – 24 (Aşırı Korku):</strong> Piyasada panik ve satış baskısının yüksek olduğu dönemleri yansıtır.</li>
<li><strong>25 – 49 (Korku):</strong> Yatırımcıların temkinli davrandığı bölge.</li>
<li><strong>50 – 74 (Açgözlülük):</strong> Risk iştahının ve alım momentumunun arttığı dönem.</li>
<li><strong>75 – 100 (Aşırı Açgözlülük):</strong> Aşırı ısınma ve sert düzeltme riskinin yükseldiği bölge.</li>
</ul>

<h2 id="nasil-kullanilir">Bu verileri nasıl takip edebilirsiniz?</h2>
<p>KryptoPanel <a href="/tr/">Canlı Dashboard</a> ekranında hem <strong>Fear &amp; Greed</strong> göstergesini hem de BTC, ETH ve diğer altcoinlerin anlık dominans oranlarını tek bakışta takip edebilirsiniz.</p>
""",
        'faq': [
            ("Bitcoin dominansı tek başına alım-satım sinyali midir?", "Hayır. Dominans, Bitcoin fiyatı yükselirken de düşerken de artabilir; her zaman toplam piyasa değeri ve hacimle birlikte değerlendirilmelidir."),
            ("Korku ve Açgözlülük Endeksi günde kaç kez güncellenir?", "Alternative.me tarafından yayınlanan endeks günlük olarak volatilite, piyasa momentumu, hacim ve dominans verilerinden hesaplanır."),
        ],
    },
]

GUIDES_EN = [
    {
        'slug': 'what-is-dca',
        'title': 'What Is Dollar-Cost Averaging (DCA) in Crypto? Formula & Examples',
        'description': 'Learn how Dollar-Cost Averaging (DCA) works in Bitcoin and crypto investing, how to calculate average cost basis, and its pros and risks.',
        'published': '2026-12-24',
        'updated': '2026-12-24',
        'related': ['what-is-bitcoin', 'what-is-cryptocurrency'],
        'tool': {
            'text': 'Test your own recurring purchase history and see your exact average cost basis.',
            'label': 'Open DCA Calculator',
            'url': '/en/dca',
        },
        'body': """
<p class="lead"><strong>Dollar-Cost Averaging (DCA)</strong> is an accumulation method where you invest a fixed dollar amount into an asset at regular intervals (weekly or monthly) regardless of its short-term price. Instead of trying to time market tops and bottoms, DCA spreads your entry price across multiple market conditions.</p>

<h2 id="how-dca-works">How does DCA work in crypto?</h2>
<p>When prices drop, your fixed dollar budget buys more units of <a href="/en/coin/bitcoin">Bitcoin</a> or <a href="/en/coin/ethereum">Ethereum</a>. When prices rise, the same budget buys fewer units. Over time, your weighted average purchase price smooths out short-term volatility.</p>

<h2 id="dca-formula">Average cost basis formula</h2>
<div class="formula">Average Cost Basis = Total Dollars Invested ÷ Total Coins Acquired</div>
<p>For example, if you invest $100 three times at prices of $50,000, $40,000, and $60,000, you spend $300 total and acquire 0.006167 BTC — giving an average cost of <strong>$48,649</strong> instead of the simple mean of $50,000.</p>

<h2 id="pros-and-risks">Benefits and limitations</h2>
<ul>
<li><strong>Removes emotional timing:</strong> Fixed schedules reduce panic selling and FOMO buying.</li>
<li><strong>Works with small budgets:</strong> You do not need a large lump sum to start tracking an accumulation plan.</li>
<li><strong>Does not guarantee profit:</strong> If an asset declines permanently, DCA lowers average cost but still results in a loss.</li>
</ul>
""",
        'faq': [
            ("Is DCA better than lump-sum investing?", "Historically, lump-sum investing can outperform in strong bull markets because capital is deployed earlier, while DCA reduces downside regret and volatility risk."),
            ("How often should you DCA into crypto?", "Most investors use weekly or monthly schedules aligned with their paycheck. Consistency matters more than picking a specific weekday."),
            ("Can I calculate DCA for altcoins too?", "Yes. KryptoPanel's free DCA Calculator supports Bitcoin, Ethereum, Solana, XRP, and 11 other major cryptocurrencies."),
        ],
    },
    {
        'slug': 'what-is-bitcoin',
        'title': 'What Is Bitcoin (BTC)? How It Works, Supply Cap & Halving Explained',
        'description': 'A clear, neutral guide to how Bitcoin works, why its supply is capped at 21 million BTC, what halving means, and how to track live BTC prices.',
        'published': '2026-12-24',
        'updated': '2026-12-24',
        'related': ['what-is-dca', 'what-is-cryptocurrency'],
        'tool': {
            'text': 'Check live Bitcoin USD & TRY spot rates, 30-day charts, and instant conversions.',
            'label': 'View Live Bitcoin Price',
            'url': '/en/coin/bitcoin',
        },
        'body': """
<p class="lead"><strong>Bitcoin (BTC)</strong> is the first decentralized digital currency, introduced in 2009 to allow peer-to-peer value transfers without relying on a central bank or payment intermediary.</p>

<h2 id="supply-cap">Why is Bitcoin limited to 21 million?</h2>
<p>Bitcoin's protocol enforces a hard supply cap of <strong>21 million coins</strong>. Every coin is divisible into 100 million smaller units called <em>satoshis</em>, meaning you can buy or transfer small fractions rather than a full BTC.</p>

<h2 id="halving">What is the Bitcoin Halving?</h2>
<p>Approximately every four years (every 210,000 blocks), the block reward paid to miners is cut in half. This event — known as the <strong>halving</strong> — slows down the issuance of new Bitcoin until the final satoshi is mined around the year 2140.</p>

<h2 id="tracking">How to track Bitcoin prices</h2>
<ul>
<li>Use the <a href="/en/coin/bitcoin">Bitcoin Price &amp; Converter page</a> for live USD/TRY rates and quick conversion tables.</li>
<li>Compare BTC against 14 top altcoins on the <a href="/en/markets">Live Markets</a> page.</li>
<li>Model long-term accumulation with the <a href="/en/dca">DCA Calculator</a>.</li>
</ul>
""",
        'faq': [
            ("Do I need to buy 1 full Bitcoin?", "No. Bitcoin is divisible to 8 decimal places (100 million satoshis), so you can purchase any small fraction."),
            ("What determines Bitcoin's price?", "Bitcoin trades 24/7 on global exchanges; its price is driven by spot supply and demand, macroeconomic liquidity, ETF flows, and market sentiment."),
            ("Is Bitcoin the same as blockchain?", "No. Blockchain is the underlying distributed ledger technology; Bitcoin is the cryptocurrency network running on top of it."),
        ],
    },
    {
        'slug': 'what-is-cryptocurrency',
        'title': 'What Is Cryptocurrency? Beginner Guide to Market Cap, Volatility & Risk',
        'description': 'Understand what cryptocurrencies are, how market capitalization and dominance work, and key risks every beginner should know.',
        'published': '2026-12-24',
        'updated': '2026-12-24',
        'related': ['what-is-bitcoin', 'what-is-dca'],
        'tool': {
            'text': 'Convert any of the top 15 cryptocurrencies to USD, TRY, or other coins instantly.',
            'label': 'Open Crypto Converter',
            'url': '/en/converter',
        },
        'body': """
<p class="lead">A <strong>cryptocurrency</strong> is a digital asset secured by cryptography and recorded on a public blockchain ledger. Unlike traditional currencies issued by central banks, most crypto networks operate on decentralized nodes worldwide.</p>

<h2 id="market-cap">Understanding Market Cap and Dominance</h2>
<div class="formula">Market Cap = Circulating Supply × Current Coin Price</div>
<p>A coin's unit price alone does not tell you how large a project is. Always look at <strong>Market Capitalization</strong> and <strong>BTC Dominance</strong> (Bitcoin's share of total crypto market value) to judge relative size and risk.</p>

<h2 id="key-risks">Key risks to keep in mind</h2>
<ul>
<li><strong>High volatility:</strong> Double-digit daily price swings are common across crypto markets.</li>
<li><strong>Custody risk:</strong> Losing private keys or using unregulated platforms can result in permanent loss of funds.</li>
<li><strong>No guaranteed returns:</strong> Treat calculators and historical data strictly as informational tools, never as financial advice.</li>
</ul>
""",
        'faq': [
            ("Why do crypto markets trade 24/7?", "Because crypto networks are decentralized and global, exchanges operate continuously without stock-market opening or closing hours."),
            ("What is the Fear & Greed Index?", "It is a composite sentiment score from 0 (Extreme Fear) to 100 (Extreme Greed) derived from volatility, momentum, and market volume."),
        ],
    },
    {
        'slug': 'how-to-calculate-crypto-profit-and-loss',
        'title': 'How to Calculate Crypto Profit and Loss (PnL): Formula, ROI & Examples',
        'description': 'Step-by-step guide to calculating cryptocurrency profit, loss (PnL), percentage ROI, and weighted average cost basis with real Bitcoin examples.',
        'published': '2026-12-24',
        'updated': '2026-12-24',
        'related': ['what-is-dca', 'bitcoin-dominance-and-fear-greed-index'],
        'tool': {
            'text': 'Enter your multiple buy entries to compute exact average cost basis and live unrealized PnL.',
            'label': 'Open DCA & PnL Calculator',
            'url': '/en/dca',
        },
        'body': """
<p class="lead">Calculating true <strong>crypto profit and loss (PnL)</strong> requires tracking your total capital invested, exact coin quantity acquired, and percentage return on investment (ROI) rather than guessing from spot price moves alone.</p>

<h2 id="pnl-formula">Crypto PnL and ROI formulas</h2>
<div class="formula">Net Profit / Loss = (Current Price − Average Entry Price) × Coin Quantity</div>
<div class="formula">ROI (%) = (Net Profit / Total Invested) × 100</div>

<h2 id="worked-example">Worked Bitcoin profit example</h2>
<p>Suppose you invest $1,200 into <a href="/en/coin/bitcoin">Bitcoin (BTC)</a> at $60,000, acquiring <strong>0.02 BTC</strong>. If BTC rises to $75,000, your position value becomes $1,500 — a net profit of <strong>+$300</strong> and an ROI of <strong>+25%</strong> (before exchange fees).</p>

<h2 id="multiple-entries">Handling multiple entries</h2>
<p>If you bought at several different prices, calculate your weighted average cost first using our <a href="/en/dca">DCA Calculator</a>, or check instant cross-currency values on the <a href="/en/converter">Crypto Converter</a>.</p>
""",
        'faq': [
            ("What is the difference between realized and unrealized PnL?", "Unrealized PnL is the paper gain or loss on coins you still hold. Realized PnL is locked in once you sell or swap the asset."),
            ("Should trading fees be included in crypto ROI?", "Yes. Adding buy/sell fees to your cost basis gives a more accurate net return, especially for frequent trades."),
        ],
    },
    {
        'slug': 'bitcoin-dominance-and-fear-greed-index',
        'title': 'Bitcoin Dominance & Fear and Greed Index Explained: Reading Market Sentiment',
        'description': 'Learn what Bitcoin Dominance (BTC.D) measures, how the 0–100 Crypto Fear & Greed Index is constructed, and how traders interpret market cycles.',
        'published': '2026-12-24',
        'updated': '2026-12-24',
        'related': ['what-is-bitcoin', 'how-to-calculate-crypto-profit-and-loss'],
        'tool': {
            'text': 'Track the live Fear & Greed gauge and BTC/ETH dominance breakdown on the main dashboard.',
            'label': 'Open Live Dashboard',
            'url': '/en/',
        },
        'body': """
<p class="lead">Understanding broad market regimes is easier when you combine <strong>Bitcoin Dominance (BTC.D)</strong> with the <strong>Crypto Fear &amp; Greed Index</strong> instead of looking at a single token chart in isolation.</p>

<h2 id="btc-dominance">What is Bitcoin Dominance (BTC.D)?</h2>
<div class="formula">BTC Dominance (%) = (Bitcoin Market Cap ÷ Total Crypto Market Cap) × 100</div>
<p>Rising dominance often signals capital rotating out of smaller altcoins into <a href="/en/coin/bitcoin">Bitcoin</a> for relative safety. Falling dominance during rising total volume frequently coincides with capital flowing into <a href="/en/coin/ethereum">Ethereum</a> and major altcoins.</p>

<h2 id="fear-greed-bands">Reading the Fear &amp; Greed Index (0–100)</h2>
<ul>
<li><strong>0 – 24 (Extreme Fear):</strong> Heavy pessimism and capitulation pressure.</li>
<li><strong>25 – 49 (Fear):</strong> Cautious positioning across spot markets.</li>
<li><strong>50 – 74 (Greed):</strong> Rising risk appetite and bullish momentum.</li>
<li><strong>75 – 100 (Extreme Greed):</strong> Overheated sentiment where sharp pullbacks become more likely.</li>
</ul>
""",
        'faq': [
            ("Can Bitcoin dominance predict altcoin season?", "It provides context on capital rotation, but it should always be read alongside total market cap and 24-hour trading volume rather than as a standalone signal."),
            ("Where does KryptoPanel get its Fear & Greed score?", "KryptoPanel displays the daily composite index sourced from Alternative.me alongside live CoinMarketCap dominance metrics."),
        ],
    },
]
