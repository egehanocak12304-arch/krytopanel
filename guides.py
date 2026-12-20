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
]