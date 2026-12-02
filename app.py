from flask import Flask, render_template, jsonify, request, redirect, Response
from flask_compress import Compress
import requests
import os
import time
import threading
from datetime import datetime, timedelta, timezone

app = Flask(__name__)

# HIZ: HTML/JSON/CSS/SVG yanıtlarını Brotli/Gzip ile sıkıştırır (ana sayfa HTML'i ~72 KB -> ~12 KB).
# Statik dosyalar (favicon vb.) tarayıcıda 7 gün önbelleğe alınır.
app.config['COMPRESS_MIMETYPES'] = ['text/html', 'text/css', 'text/xml', 'text/plain', 'application/json',
                                    'application/javascript', 'application/xml', 'image/svg+xml']
app.config['COMPRESS_ALGORITHM'] = ['br', 'gzip']
app.config['COMPRESS_MIN_SIZE'] = 500
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 7 * 24 * 3600
Compress(app)


@app.template_filter('format_price')
def format_price(value):
    """
    Fiyatları akıllıca formatlar: 1$ ve üzeri fiyatlarda standart 2 ondalık
    basamak yeterlidir, ama SHIB gibi çok düşük fiyatlı coinlerde 2 ondalık
    basamak her zaman "$0.00" gösterip yanıltıcı oluyordu. Bu filtre, fiyat
    ne kadar küçükse o kadar fazla ondalık basamak göstererek gerçek değeri
    yansıtır.
    """
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "0.00"

    abs_value = abs(value)
    if abs_value == 0:
        decimals = 2
    elif abs_value >= 0.01:
        # 1 sentin üzeri: standart 2 ondalık basamak zaten yeterli ve
        # 0.00'a yuvarlanmaz (örn. MATIC $0.13, DOGE $0.08 eskisi gibi kalır)
        decimals = 2
    elif abs_value >= 0.0001:
        decimals = 6
    else:
        decimals = 8

    return f"{value:,.{decimals}f}"

# NOT: CoinGecko gibi bazı ücretsiz API'ler, User-Agent başlığı olmayan
# istekleri (özellikle Render/Heroku gibi paylaşılan bulut IP'lerinden
# gelenleri) şüpheli/bot trafiği sayıp engelleyebiliyor. Bu yüzden tüm
# dış API isteklerinde standart bir tarayıcı User-Agent'ı gönderiyoruz.
HTTP_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (compatible; KryptoPanel/1.0; +https://kryptopanel.onrender.com)'
}

# NOT: CoinGecko'nun ücretsiz "Demo" API anahtarı (coingecko.com/en/api/pricing
# üzerinden ücretsiz alınır) paylaşılan/anonim IP kotası yerine size özel bir
# kota tanır. Render'da COINGECKO_API_KEY ortam değişkenini eklediğinizde bu
# kod otomatik olarak devreye girer - başka hiçbir değişiklik gerekmez.
# Anahtar eklenmemişse anonim (paylaşılan kota ile) çalışmaya devam eder.
COINGECKO_API_KEY = os.environ.get('COINGECKO_API_KEY', '')
# ÖNEMLİ: API anahtarı SADECE CoinGecko isteklerine gönderilir. Önceden anahtar genel
# HTTP_HEADERS'a ekleniyordu ve Alternative.me'ye giden isteğe de sızıyordu.
COINGECKO_HEADERS = dict(HTTP_HEADERS)
if COINGECKO_API_KEY:
    COINGECKO_HEADERS['x-cg-demo-api-key'] = COINGECKO_API_KEY

SUPPORTED_LANGS = ['tr', 'en']
DEFAULT_LANG = 'tr'

SUPPORTED_COINS = {
    'bitcoin': {'name': 'Bitcoin', 'symbol': 'BTC', 'icon': 'https://assets.coingecko.com/coins/images/1/large/bitcoin.png'},
    'ethereum': {'name': 'Ethereum', 'symbol': 'ETH', 'icon': 'https://assets.coingecko.com/coins/images/279/large/ethereum.png'},
    'binancecoin': {'name': 'BNB', 'symbol': 'BNB', 'icon': 'https://assets.coingecko.com/coins/images/825/large/bnb-icon2_2x.png'},
    'solana': {'name': 'Solana', 'symbol': 'SOL', 'icon': 'https://assets.coingecko.com/coins/images/4128/large/solana.png'},
    'ripple': {'name': 'Ripple', 'symbol': 'XRP', 'icon': 'https://assets.coingecko.com/coins/images/44/large/xrp-symbol-white-128.png'},
    'dogecoin': {'name': 'Dogecoin', 'symbol': 'DOGE', 'icon': 'https://assets.coingecko.com/coins/images/5/large/dogecoin.png'},
    'cardano': {'name': 'Cardano', 'symbol': 'ADA', 'icon': 'https://assets.coingecko.com/coins/images/975/large/cardano.png'},
    'avalanche-2': {'name': 'Avalanche', 'symbol': 'AVAX', 'icon': 'https://assets.coingecko.com/coins/images/12559/large/Avalanche_Circle_RedWhite_Trans.png'},
    'chainlink': {'name': 'Chainlink', 'symbol': 'LINK', 'icon': 'https://assets.coingecko.com/coins/images/877/large/chainlink-new-logo.png'},
    'polkadot': {'name': 'Polkadot', 'symbol': 'DOT', 'icon': 'https://assets.coingecko.com/coins/images/12171/large/polkadot.png'},
    'matic-network': {'name': 'Polygon', 'symbol': 'MATIC', 'icon': 'https://assets.coingecko.com/coins/images/4713/large/polygon.png'},
    'shiba-inu': {'name': 'Shiba Inu', 'symbol': 'SHIB', 'icon': 'https://assets.coingecko.com/coins/images/11939/large/shiba.png'},
    'uniswap': {'name': 'Uniswap', 'symbol': 'UNI', 'icon': 'https://assets.coingecko.com/coins/images/12504/large/uniswap-uni.png'},
    'litecoin': {'name': 'Litecoin', 'symbol': 'LTC', 'icon': 'https://assets.coingecko.com/coins/images/2/large/litecoin.png'},
    'near': {'name': 'NEAR Protocol', 'symbol': 'NEAR', 'icon': 'https://assets.coingecko.com/coins/images/10365/large/near.png'}
}

# HIZ: CoinGecko ikonları 'large' (250px) yerine 'small' (64px) boyutunda yüklenir; 24-32px gösterim için
# 2x ekranlarda bile yeterli ve çok daha hafif. 'small' adresi bulunamazsa şablonlardaki onerror
# otomatik olarak eski 'large' adrese döner (bkz. index.html / markets.html).
for _coin in SUPPORTED_COINS.values():
    _coin['icon_small'] = _coin['icon'].replace('/large/', '/small/')

# --- Arayüz metinleri: base.html'deki eski i18nData objesinden taşındı ---
# Artık sunucu tarafında render ediliyor, JavaScript'e bağımlı değil.
TRANSLATIONS = {
    'tr': {
        'menu_dashboard': 'Dashboard',
        'menu_markets': 'Piyasalar',
        'menu_dca': 'DCA Hesaplayıcı',
        'menu_converter': 'Dönüştürücü',
        'timer_prices': 'Fiyat:',
        'timer_chart': 'Grafik:',
        'global_market_cap': 'Küresel Piyasa Değeri',
        'global_volume': '24s Toplam Hacim',
        'title_converter': 'Kripto Dönüştürücü',
        'label_direction': 'Çeviri Yönü',
        'opt_swap': 'Kripto -> Kripto (Takas)',
        'label_search': 'Kripto Ara (Sembol)',
        'label_source_coin': 'Kaynak Kripto Para',
        'label_target_coin': 'Hedef Kripto Para',
        'label_amount': 'Miktar',
        'btn_convert': 'DÖNÜŞTÜR',
        'stat_high': 'En Yüksek',
        'stat_low': 'En Düşük',
        'stat_avg': 'Ortalama',
        'title_dca': 'Ortalama Maliyet (DCA) Hesaplayıcı',
        'label_select_crypto': 'Kripto Para Seçin',
        'label_interval': 'Yatırım Aralığı',
        'opt_daily': 'Günlük',
        'opt_weekly': 'Haftalık',
        'opt_monthly': 'Aylık',
        'label_count': 'Yatırım Sayısı',
        'btn_add_trade': '+ Yeni Alım Satım Ekle',
        'title_how_to': 'Araçlar Nasıl Kullanılır?',
        'desc_how_to': 'KryptoPanel araçlarını kullanarak yatırım stratejilerinizi optimize edin.',
        'guide_converter_title': 'Dönüştürücü',
        'guide_converter_desc': 'Hızlı ve güvenli kripto para dönüşümleri',
        'guide_dca_title': 'DCA Hesaplayıcı',
        'guide_dca_desc': 'Ortalama maliyetinizi hesaplayın',
        'guide_market_title': 'Piyasa Verileri',
        'guide_market_desc': 'Güncel piyasa verilerini takip edin',
        'guide_portal_title': 'Hesaplama Portalı',
        'guide_portal_desc': 'Matematiksel stratejilerinizi oluşturun',
        'footer_rights': 'Tüm hakları saklıdır.',
        'meta_title': 'KryptoPanel - Kripto Hesaplama ve Analiz Portalı',
        'meta_description': 'Canlı kripto para fiyatları, piyasa radarı, DCA hesaplayıcısı ve kripto para dönüştürücü. Bitcoin ve altcoinleri tek ekranda takip edin.',
        'converter_page_title': 'Kripto Para Dönüştürücü - Anlık BTC, ETH, USD, TRY Kur Hesaplama | KryptoPanel',
        'converter_page_description': 'Bitcoin, Ethereum ve tüm altcoinleri USD, TRY ve birbirleri arasında anlık piyasa verileriyle dönüştürün. Ücretsiz kripto para hesaplayıcı.',
        'converter_heading': 'Kripto Para ve Fiat Dönüştürücü',
        'converter_subheading': 'Anlık piyasa verileriyle kripto paralar ve itibari para birimleri (USD, TRY) arasında çapraz kurlar hesaplayın.',
        'title_converter_form': 'Hesaplama Parametreleri',
        'title_conversion_summary': 'Canlı Dönüşüm Özeti',
        'lbl_you_pay': 'Harcanan Miktar',
        'lbl_you_get': 'Tahmini Alınacak Miktar',
        'opt_usd_to_crypto': 'USD -> Kripto',
        'opt_crypto_to_fiat': 'Kripto -> USD / TRY',
        'placeholder_amount': 'Örn. 1 veya 100',
        'dca_page_title': 'DCA Hesaplayıcı - Kademeli Alım (Dolar Maliyet Ortalaması) Simülatörü | KryptoPanel',
        'dca_page_description': 'Bitcoin ve altcoinler için DCA (Dollar-Cost Averaging) stratejinizi simüle edin. Ortalama maliyetinizi ve anlık kâr/zarar durumunuzu hesaplayın.',
        'dca_heading': 'DCA (Dolar Maliyet Ortalaması) Simülatörü',
        'dca_subheading': 'Kademeli alım stratejilerinizi hesaplayın, ortalama maliyetinizi ve canlı kâr/zarar durumunuzu analiz edin.',
        'title_dca_form': 'Alım Satım Parametreleri',
        'label_purchases': 'Alım Geçmişiniz',
        'stat_total_invested': 'Toplam Yatırım',
        'stat_avg_cost': 'Ortalama Maliyet',
        'stat_net_pnl': 'Net Kâr / Zarar',
        'title_dca_chart': 'Yatırım vs Güncel Değer Analizi',
        'placeholder_amount_invested': 'Yatırılan Tutar ($)',
        'placeholder_purchase_price': 'Alış Fiyatı ($)',
        'chart_label_invested': 'Toplam Yatırılan',
        'chart_label_current': 'Güncel Değer',
        'markets_page_title': 'Kripto Piyasaları - Canlı Bitcoin, Ethereum ve Altcoin Fiyatları | KryptoPanel',
        'markets_page_description': 'En popüler 15 kripto paranın canlı USD/TRY fiyatlarını, 24 saatlik değişim oranlarını ve hacimlerini anlık olarak takip edin.',
        'markets_heading': 'Tüm Kripto Piyasaları',
        'markets_subheading': 'En popüler 15 varlığın canlı fiyatlarını, hacimlerini ve 24s değişimlerini takip edin.',
        'th_asset': 'Varlık İsmi',
        'th_price_usd': 'Fiyat (USD)',
        'th_price_try': 'Fiyat (TRY)',
        'th_change_24h': '24s Değişim',
        'th_action': 'İşlem',
        'btn_chart': 'Grafik',
        'search_placeholder': 'Coin ara (Örn: BTC, Sol...)',
        'dashboard_heading': 'Canlı Kripto Piyasası Dashboard',
        'dashboard_subheading': 'Bitcoin, Ethereum ve tüm altcoinler için anlık fiyat, grafik ve piyasa özeti tek ekranda.',
        'title_radar': 'Piyasa Radarı',
        'tab_gainers': '🚀 Yükselenler',
        'tab_losers': '🔻 Düşenler',
        'tab_trending': '✨ Trend',
        'title_snapshot': 'Piyasa Özeti (Snapshot)',
        'lbl_fear_greed': 'Korku & Açgözlülük',
        'val_greed': '68 (Açgözlü)',
        'lbl_btc_dominance': 'BTC Liderliği (Dominans)',
        'lbl_eth_dominance': 'ETH Liderliği (Dominans)',
        'lbl_market_status': 'Piyasa Hacim Durumu',
        'val_active': 'Yüksek Hacim',
        'chart_trend_24h': 'Son 24 Saatlik Trend',
        'chart_trend_days_template': 'Son {days} Günlük Trend',
        'footer_about': 'Hakkımızda',
        'footer_privacy': 'Gizlilik Politikası',
        'footer_risk': 'Risk Uyarısı',
        'footer_contact': 'İletişim',
        'about_page_title': 'Hakkımızda - KryptoPanel',
        'about_page_description': 'KryptoPanel kimdir, ne amaçla kuruldu ve hangi araçları sunar - buradan öğrenebilirsiniz.',
        'privacy_page_title': 'Gizlilik Politikası - KryptoPanel',
        'privacy_page_description': 'KryptoPanel hangi verileri toplar, çerezleri nasıl kullanır ve Google AdSense reklamları gizliliğinizi nasıl etkiler - detaylar burada.',
        'risk_page_title': 'Risk Uyarısı - KryptoPanel',
        'risk_page_description': 'KryptoPanel verilerinin yatırım tavsiyesi olmadığını, kripto para yatırımının risklerini ve sorumluluk reddini öğrenin.',
        'contact_page_title': 'İletişim - KryptoPanel',
        'contact_page_description': 'Sorularınız, geri bildirimleriniz veya düzeltme talepleriniz için KryptoPanel ile nasıl iletişime geçebileceğinizi öğrenin.',
        'price_updated_label': 'Fiyatlar son güncelleme:',
        'price_stale_warning': 'Fiyat kaynağına ulaşılamıyor, gösterilen fiyatlar eski olabilir.',
        'price_unavailable': 'Fiyat verisi şu an alınamıyor.',
        'minutes_ago': 'dk önce',
    },
    'en': {
        'menu_dashboard': 'Dashboard',
        'menu_markets': 'Markets',
        'menu_dca': 'DCA Calculator',
        'menu_converter': 'Converter',
        'timer_prices': 'Prices:',
        'timer_chart': 'Chart:',
        'global_market_cap': 'Global Market Cap',
        'global_volume': '24h Volume',
        'title_converter': 'Crypto Converter',
        'label_direction': 'Conversion Direction',
        'opt_swap': 'Crypto -> Crypto (Swap)',
        'label_search': 'Search Crypto (Symbol)',
        'label_source_coin': 'Source Cryptocurrency',
        'label_target_coin': 'Target Cryptocurrency',
        'label_amount': 'Amount',
        'btn_convert': 'CONVERT',
        'stat_high': 'Highest',
        'stat_low': 'Lowest',
        'stat_avg': 'Average',
        'title_dca': 'Dollar-Cost Averaging (DCA)',
        'label_select_crypto': 'Select Cryptocurrency',
        'label_interval': 'Investment Interval',
        'opt_daily': 'Daily',
        'opt_weekly': 'Weekly',
        'opt_monthly': 'Monthly',
        'label_count': 'Number of Investments',
        'btn_add_trade': '+ Add New Purchase',
        'title_how_to': 'How to Use Tools?',
        'desc_how_to': 'Optimize your investment strategies using KryptoPanel tools.',
        'guide_converter_title': 'Converter',
        'guide_converter_desc': 'Fast and secure crypto conversions',
        'guide_dca_title': 'DCA Calculator',
        'guide_dca_desc': 'Calculate your average cost basis',
        'guide_market_title': 'Market Data',
        'guide_market_desc': 'Track real-time market data',
        'guide_portal_title': 'Calculation Portal',
        'guide_portal_desc': 'Build your mathematical strategies',
        'footer_rights': 'All rights reserved.',
        'meta_title': 'KryptoPanel - Live Crypto & Market Tracking Terminal',
        'meta_description': 'Live cryptocurrency prices, market radar, DCA calculator and crypto converter. Track Bitcoin and altcoins on a single screen.',
        'converter_page_title': 'Crypto Converter - Live BTC, ETH, USD, TRY Rate Calculator | KryptoPanel',
        'converter_page_description': 'Convert Bitcoin, Ethereum and all altcoins to USD, TRY and each other using real-time market data. Free crypto currency calculator.',
        'converter_heading': 'Crypto & Fiat Converter',
        'converter_subheading': 'Calculate cross rates between cryptocurrencies and fiat currencies (USD, TRY) using real-time data.',
        'title_converter_form': 'Calculation Parameters',
        'title_conversion_summary': 'Live Conversion Summary',
        'lbl_you_pay': 'You Send',
        'lbl_you_get': 'You Receive (Est.)',
        'opt_usd_to_crypto': 'USD -> Crypto',
        'opt_crypto_to_fiat': 'Crypto -> USD / TRY',
        'placeholder_amount': 'e.g. 1 or 100',
        'dca_page_title': 'DCA Calculator - Dollar-Cost Averaging Simulator | KryptoPanel',
        'dca_page_description': 'Simulate your DCA (Dollar-Cost Averaging) strategy for Bitcoin and altcoins. Calculate your average cost basis and live profit/loss.',
        'dca_heading': 'DCA (Dollar-Cost Averaging) Simulator',
        'dca_subheading': 'Calculate your dollar-cost averaging strategies, track average cost basis, and live PnL.',
        'title_dca_form': 'Trade Parameters',
        'label_purchases': 'Purchase History',
        'stat_total_invested': 'Total Invested',
        'stat_avg_cost': 'Average Cost Basis',
        'stat_net_pnl': 'Net PnL',
        'title_dca_chart': 'Invested vs Current Value Analysis',
        'placeholder_amount_invested': 'Amount Invested ($)',
        'placeholder_purchase_price': 'Purchase Price ($)',
        'chart_label_invested': 'Total Invested',
        'chart_label_current': 'Current Value',
        'markets_page_title': 'Crypto Markets - Live Bitcoin, Ethereum & Altcoin Prices | KryptoPanel',
        'markets_page_description': 'Track live USD/TRY prices, 24-hour change rates and volumes of the top 15 cryptocurrencies in real time.',
        'markets_heading': 'All Crypto Markets',
        'markets_subheading': 'Track live prices, volumes, and 24h changes of top 15 assets.',
        'th_asset': 'Asset Name',
        'th_price_usd': 'Price (USD)',
        'th_price_try': 'Price (TRY)',
        'th_change_24h': '24h Change',
        'th_action': 'Action',
        'btn_chart': 'Chart',
        'search_placeholder': 'Search coin (e.g. BTC, Sol...)',
        'dashboard_heading': 'Live Crypto Market Dashboard',
        'dashboard_subheading': 'Real-time prices, charts and market overview for Bitcoin, Ethereum and all altcoins in one screen.',
        'title_radar': 'Market Radar',
        'tab_gainers': '🚀 Top Gainers',
        'tab_losers': '🔻 Top Losers',
        'tab_trending': '✨ Trending',
        'title_snapshot': 'Market Snapshot',
        'lbl_fear_greed': 'Fear & Greed',
        'val_greed': '68 (Greed)',
        'lbl_btc_dominance': 'BTC Dominance',
        'lbl_eth_dominance': 'ETH Dominance',
        'lbl_market_status': 'Market Volume Status',
        'val_active': 'High Volume',
        'chart_trend_24h': 'Last 24 Hours Trend',
        'chart_trend_days_template': 'Last {days} Days Trend',
        'footer_about': 'About Us',
        'footer_privacy': 'Privacy Policy',
        'footer_risk': 'Risk Disclaimer',
        'footer_contact': 'Contact',
        'about_page_title': 'About Us - KryptoPanel',
        'about_page_description': 'Learn who is behind KryptoPanel, why it was built, and what tools it offers.',
        'privacy_page_title': 'Privacy Policy - KryptoPanel',
        'privacy_page_description': 'Learn what data KryptoPanel collects, how cookies are used, and how Google AdSense ads may affect your privacy.',
        'risk_page_title': 'Risk Disclaimer - KryptoPanel',
        'risk_page_description': 'Learn that KryptoPanel data is not investment advice, the risks of cryptocurrency investing, and our liability disclaimer.',
        'contact_page_title': 'Contact - KryptoPanel',
        'contact_page_description': 'Learn how to reach KryptoPanel for questions, feedback, or correction requests.',
        'price_updated_label': 'Prices last updated:',
        'price_stale_warning': 'Price source unavailable, displayed prices may be outdated.',
        'price_unavailable': 'Price data is currently unavailable.',
        'minutes_ago': 'min ago',
    }
}

price_cache = {}
# Fiyat verisi 5 dakika cache'lenir (önceden 60 sn). Ana sayfanın otomatik yenileme
# sayacı (base.html) da aynı süreye ayarlı; ikisi birlikte değiştirilmelidir.
# Amaç: CoinGecko Demo planının aylık 10.000 kredisini ziyaretçi başına ~3 kat
# daha az harcamak.
PRICE_CACHE_SECONDS = 300
# Bu süreden eski fiyat 'güncellenemiyor' uyarısıyla gösterilir (en az bir yenileme kaçmış demektir)
PRICE_STALE_SECONDS = 2 * PRICE_CACHE_SECONDS + 60
chart_cache = {}
global_cache = {}
# Küresel veri (toplam piyasa değeri, hacim, dominans) çok yavaş değişir; 15 dakika cache'lenir.
GLOBAL_CACHE_SECONDS = 900


# --- Harici servis hata/kota geri çekilmesi (backoff) -----------------------
# CoinGecko hata verirse (kota bitti, 429, engel, ağ sorunu) her sayfa açılışında
# yeniden denemek siteyi yavaşlatır ve limiti zorlar. Bunun yerine art arda her
# hatada bekleme süresi 60 -> 120 -> 240 ... en fazla 600 sn'ye uzar; bu sürede
# istek ATILMAZ ve son başarılı (eski ama gerçek) veri gösterilir.
BACKOFF_BASE_SECONDS = 60
BACKOFF_MAX_SECONDS = 600
_upstream_state = {}  # servis adı -> {'failures': n, 'until': datetime}


def _upstream_blocked(name):
    state = _upstream_state.get(name)
    return bool(state) and datetime.now() < state['until']


def _upstream_failed(name):
    state = _upstream_state.setdefault(name, {'failures': 0, 'until': datetime.min})
    state['failures'] += 1
    wait = min(BACKOFF_BASE_SECONDS * 2 ** (state['failures'] - 1), BACKOFF_MAX_SECONDS)
    state['until'] = datetime.now() + timedelta(seconds=wait)
    print(f"[backoff] {name}: art arda {state['failures']}. hata, {wait} sn boyunca istek atılmayacak")


def _upstream_ok(name):
    _upstream_state.pop(name, None)


def _global_fallback():
    if 'data' in global_cache:
        return global_cache['data']
    return {'total_market_cap': 2274524321232, 'total_volume': 65590625138, 'btc_dominance': 0.0, 'eth_dominance': 0.0}


def _crypto_fallback():
    if 'data' in price_cache:
        return price_cache['data']
    return {coin: {'usd': 0.0, 'try': 0.0, 'usd_24h_change': 0.0} for coin in SUPPORTED_COINS}


# Gunicorn artık birden çok thread ile çalışıyor (gunicorn.conf.py). Cache süresi dolduğu anda aynı anda
# gelen birkaç ziyaretçi her biri CoinGecko'ya ayrı istek atıp krediyi katlamasın diye yenileme kilitlidir:
# ilk thread yeniler, diğerleri bekleyip hazır veriyi kullanır.
_price_lock = threading.Lock()
_global_lock = threading.Lock()
_fear_lock = threading.Lock()
_chart_lock = threading.Lock()


def get_global_data():
    if 'data' in global_cache and (datetime.now() - global_cache['time']) < timedelta(seconds=GLOBAL_CACHE_SECONDS):
        return global_cache['data']
    with _global_lock:
        return _fetch_global_data()  # içeride cache tekrar kontrol edilir (başka thread yenilemiş olabilir)


def _fetch_global_data():
    now = datetime.now()
    if 'data' in global_cache and (now - global_cache['time']) < timedelta(seconds=GLOBAL_CACHE_SECONDS):
        return global_cache['data']
    if _upstream_blocked('coingecko'):
        return _global_fallback()
    try:
        res = requests.get('https://api.coingecko.com/api/v3/global', headers=COINGECKO_HEADERS, timeout=10).json()
        if 'data' not in res:
            # CoinGecko genelde rate-limit/hata durumunda {"status": {...}}
            # gibi farklı bir yapı döndürür - bunu doğrudan loglayınca
            # "429 rate limit" gibi asıl sebebi net görürüz.
            print(f"[get_global_data] Beklenmeyen CoinGecko yanıtı: {res}")
            raise ValueError("CoinGecko yanıtında 'data' anahtarı yok")
        dominance = res['data'].get('market_cap_percentage', {})
        data = {
            'total_market_cap': res['data']['total_market_cap']['usd'],
            'total_volume': res['data']['total_volume']['usd'],
            'btc_dominance': dominance.get('btc', 0.0),
            'eth_dominance': dominance.get('eth', 0.0),
        }
        global_cache['data'] = data
        global_cache['time'] = now
        _upstream_ok('coingecko')
        return data
    except Exception as e:
        # NOT: hatayı loglara yazdırıyoruz - Render/hosting panelindeki
        # "Logs" sekmesinde görünür, ileride benzer bir sorun çıkarsa
        # sebebini tahmin etmek yerine doğrudan görebilirsiniz.
        print(f"[get_global_data] API hatası: {e}")
        _upstream_failed('coingecko')
        # ÖNCE: daha önce başarıyla çekilmiş (biraz eski ama GERÇEK) veri
        # varsa onu göster - kota/rate-limit geçici bir sorunsa kullanıcı
        # hâlâ gerçeğe yakın bir sayı görür, sabit/yanlış bir sayı değil.
        if 'data' in global_cache:
            return global_cache['data']
        # SON ÇARE: hiç başarılı veri hiç çekilememişse (örn. site yeni
        # açıldı ve ilk istekte de hata alındıysa) bu yedek sayılar gösterilir.
        return {'total_market_cap': 2274524321232, 'total_volume': 65590625138, 'btc_dominance': 0.0, 'eth_dominance': 0.0}


FEAR_GREED_LABELS = {
    'Extreme Fear': {'tr': 'Aşırı Korku', 'en': 'Extreme Fear'},
    'Fear': {'tr': 'Korku', 'en': 'Fear'},
    'Neutral': {'tr': 'Nötr', 'en': 'Neutral'},
    'Greed': {'tr': 'Açgözlü', 'en': 'Greed'},
    'Extreme Greed': {'tr': 'Aşırı Açgözlü', 'en': 'Extreme Greed'},
}
fear_greed_cache = {}


def get_fear_greed(lang='tr'):
    if 'data' in fear_greed_cache and (datetime.now() - fear_greed_cache['time']) < timedelta(hours=1):
        return _fetch_fear_greed(lang)  # taze: ağ isteği yok, kilit gerekmez
    with _fear_lock:
        return _fetch_fear_greed(lang)


def _fetch_fear_greed(lang='tr'):
    """
    Alternative.me'nin ücretsiz Fear & Greed Index API'sinden gerçek veri
    çeker. Önceden index.html'de sabit "68 (Açgözlü)" yazıyordu - artık
    gerçek, güncel değer gösteriliyor.
    """
    now = datetime.now()
    if 'data' in fear_greed_cache and (now - fear_greed_cache['time']) < timedelta(hours=1):
        value, classification = fear_greed_cache['data']
    elif _upstream_blocked('alternative'):
        value, classification = fear_greed_cache.get('data', (50, 'Neutral'))
    else:
        try:
            res = requests.get('https://api.alternative.me/fng/?limit=1', headers=HTTP_HEADERS, timeout=10).json()
            entry = res['data'][0]
            value = int(entry['value'])
            classification = entry['value_classification']
            fear_greed_cache['data'] = (value, classification)
            fear_greed_cache['time'] = now
            _upstream_ok('alternative')
        except Exception as e:
            print(f"[get_fear_greed] API hatası: {e}")
            _upstream_failed('alternative')
            if 'data' in fear_greed_cache:
                value, classification = fear_greed_cache['data']
            else:
                value, classification = 50, 'Neutral'

    label = FEAR_GREED_LABELS.get(classification, {}).get(lang, classification)
    return {'value': value, 'label': f"{value} ({label})"}


def get_volume_status(total_volume, total_market_cap, lang='tr'):
    """
    Hacim/piyasa değeri oranına göre basit bir sınıflandırma yapar.
    Önceden her zaman sabit "Yüksek Hacim" yazıyordu.
    """
    if total_market_cap <= 0:
        ratio = 0
    else:
        ratio = total_volume / total_market_cap

    labels = {
        'high': {'tr': 'Yüksek Hacim', 'en': 'High Volume'},
        'medium': {'tr': 'Orta Hacim', 'en': 'Medium Volume'},
        'low': {'tr': 'Düşük Hacim', 'en': 'Low Volume'},
    }
    if ratio >= 0.05:
        level = 'high'
    elif ratio >= 0.02:
        level = 'medium'
    else:
        level = 'low'

    # Görsel çubuk için 0-100 arası kabaca ölçeklenmiş bir yüzde
    bar_percent = min(round(ratio * 1000), 100)
    return {'label': labels[level][lang], 'level': level, 'bar_percent': bar_percent}


def get_crypto_data():
    if 'data' in price_cache and (datetime.now() - price_cache['time']) < timedelta(seconds=PRICE_CACHE_SECONDS):
        return price_cache['data']
    with _price_lock:
        return _fetch_crypto_data()


def _fetch_crypto_data():
    now = datetime.now()
    if 'data' in price_cache and (now - price_cache['time']) < timedelta(seconds=PRICE_CACHE_SECONDS):
        return price_cache['data']
    if _upstream_blocked('coingecko'):
        return _crypto_fallback()

    ids = ','.join(SUPPORTED_COINS.keys())
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={ids}&vs_currencies=usd,try&include_24hr_change=true"
    try:
        res = requests.get(url, headers=COINGECKO_HEADERS, timeout=10).json()
        if not isinstance(res, dict) or not any(coin_id in res for coin_id in SUPPORTED_COINS.keys()):
            print(f"[get_crypto_data] Beklenmeyen CoinGecko yanıtı: {res}")
            raise ValueError("CoinGecko yanıtı beklenen coin verilerini içermiyor")
        cleaned_data = {}
        for coin_id in SUPPORTED_COINS.keys():
            coin_res = res.get(coin_id, {})
            usd_val = coin_res.get('usd') if coin_res.get('usd') is not None else 0.0
            try_val = coin_res.get('try') if coin_res.get('try') is not None else 0.0
            change_val = coin_res.get('usd_24h_change') if coin_res.get('usd_24h_change') is not None else 0.0

            cleaned_data[coin_id] = {
                'usd': usd_val,
                'try': try_val,
                'usd_24h_change': change_val
            }

        price_cache['data'] = cleaned_data
        price_cache['time'] = now
        price_cache['ts'] = time.time()
        _upstream_ok('coingecko')
        return cleaned_data
    except Exception as e:
        print(f"[get_crypto_data] API hatası: {e}")
        _upstream_failed('coingecko')
        if 'data' in price_cache:
            return price_cache['data']
        return {coin: {'usd': 0.0, 'try': 0.0, 'usd_24h_change': 0.0} for coin in SUPPORTED_COINS}


@app.context_processor
def inject_price_status():
    """
    Fiyat verisinin ne kadar taze olduğunu şablonlara verir (_price_status.html). CoinGecko
    kota/hata yüzünden fiyatlar donarsa kullanıcı bunu görsün: aksi halde eski fiyatlar
    "canlı" gibi görünürdü. Saat, Türkçe sayfada Türkiye saatiyle, İngilizce sayfada UTC.
    """
    ts = price_cache.get('ts')
    lang = (request.view_args or {}).get('lang', 'tr')
    if not ts:
        return {'price_status': {'known': False, 'stale': True, 'time': '', 'age_minutes': 0}}
    age = max(0, time.time() - ts)
    if lang == 'en':
        stamp = datetime.fromtimestamp(ts, timezone.utc).strftime('%H:%M') + ' UTC'
    else:
        stamp = datetime.fromtimestamp(ts, TURKEY_TZ).strftime('%H:%M')
    return {'price_status': {'known': True, 'stale': age > PRICE_STALE_SECONDS, 'time': stamp, 'age_minutes': int(age // 60)}}


@app.route('/')
def root_redirect():
    return redirect(f'/{DEFAULT_LANG}/')


@app.route('/<lang>/')
def index(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/')

    crypto_data = get_crypto_data()
    sorted_coins = []
    for coin_id, info in SUPPORTED_COINS.items():
        data = crypto_data.get(coin_id, {})
        change = data.get('usd_24h_change', 0.0) if data.get('usd_24h_change') is not None else 0.0
        price_usd = data.get('usd', 0.0) if data.get('usd') is not None else 0.0
        price_try = data.get('try', 0.0) if data.get('try') is not None else 0.0

        sorted_coins.append({
            'id': coin_id,
            'name': info['name'],
            'symbol': info['symbol'],
            'icon': info['icon'],
            'icon_small': info['icon_small'],
            'price_usd': price_usd,
            'price_try': price_try,
            'change': change
        })

    gainers = sorted(sorted_coins, key=lambda x: x['change'], reverse=True)[:5]
    losers = sorted(sorted_coins, key=lambda x: x['change'])[:5]
    trending = sorted_coins[:5]

    global_data = get_global_data()
    fear_greed = get_fear_greed(lang)
    volume_status = get_volume_status(global_data['total_volume'], global_data['total_market_cap'], lang)

    return render_template(
        'index.html',
        active_page='dashboard',
        lang=lang,
        t=TRANSLATIONS[lang],
        crypto_data=crypto_data,
        coins_info=SUPPORTED_COINS,
        global_data=global_data,
        fear_greed=fear_greed,
        volume_status=volume_status,
        gainers=gainers,
        losers=losers,
        trending=trending
    )


@app.route('/<lang>/markets')
def markets(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/markets')
    return render_template(
        'markets.html', active_page='markets', lang=lang, t=TRANSLATIONS[lang],
        crypto_data=get_crypto_data(), coins_info=SUPPORTED_COINS,
        global_data=get_global_data()
    )


@app.route('/<lang>/dca')
def dca(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/dca')
    return render_template(
        'dca.html', active_page='dca', lang=lang, t=TRANSLATIONS[lang],
        crypto_data=get_crypto_data(), coins_info=SUPPORTED_COINS
    )


@app.route('/<lang>/converter')
def converter(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/converter')
    return render_template(
        'converter.html', active_page='converter', lang=lang, t=TRANSLATIONS[lang],
        crypto_data=get_crypto_data(), coins_info=SUPPORTED_COINS
    )


@app.route('/<lang>/news')
def news_removed(lang):
    # Haber bölümü kaldırıldı (kaynakların kullanım şartları ticari/otomatik kullanıma izin vermiyor).
    # Eski bağlantılar ve Google'ın indekslemiş olabileceği adresler ana sayfaya kalıcı (301) yönlendirilir.
    target = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG
    return redirect(f'/{target}/', code=301)


@app.route('/<lang>/about')
def about(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/about')
    return render_template('about.html', active_page='about', lang=lang, t=TRANSLATIONS[lang])


@app.route('/<lang>/privacy')
def privacy(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/privacy')
    return render_template('privacy.html', active_page='privacy', lang=lang, t=TRANSLATIONS[lang])


@app.route('/<lang>/risk-disclaimer')
def risk_disclaimer(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/risk-disclaimer')
    return render_template('risk_disclaimer.html', active_page='risk', lang=lang, t=TRANSLATIONS[lang])


@app.route('/<lang>/contact')
def contact(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/contact')
    return render_template('contact.html', active_page='contact', lang=lang, t=TRANSLATIONS[lang])


# Sadece arayüzün gerçekten kullandığı zaman aralıkları kabul edilir. Önceden
# "days" değeri doğrulanmıyordu: her farklı değer (?days=2, ?days=3 ...) ayrı bir
# cache anahtarı olup CoinGecko'ya yeni istek attırıyor, biri döngüyle çağırsa
# aylık 10.000 kredi dakikalar içinde tükenebiliyordu.
# Değer = cache süresi (saniye). 7 ve 30 günlük grafik günlük veri noktası
# kullandığı için dakikalar içinde anlamlı değişmez, uzun cache'lenir.
CHART_CACHE_SECONDS = {'1': 900, '7': 900, '30': 900}


def _chart_cached(cache_key, days, allow_stale=False):
    entry = chart_cache.get(cache_key)
    if not entry:
        return None
    data, cached_time = entry
    if allow_stale or (datetime.now() - cached_time) < timedelta(seconds=CHART_CACHE_SECONDS[days]):
        return data
    return None


@app.route('/api/chart/<coin_id>')
def get_chart_data(coin_id):
    if coin_id not in SUPPORTED_COINS:
        return jsonify({'error': 'Geçersiz coin'}), 400
    days = request.args.get('days', '7')
    if days not in CHART_CACHE_SECONDS:
        return jsonify({'error': 'Geçersiz süre'}), 400
    cache_key = f"{coin_id}_{days}"

    fresh = _chart_cached(cache_key, days)
    if fresh is not None:
        return jsonify(fresh)
    with _chart_lock:
        fresh = _chart_cached(cache_key, days)  # başka thread yenilemiş olabilir
        if fresh is not None:
            return jsonify(fresh)
        stale = _chart_cached(cache_key, days, allow_stale=True)
        empty = {'labels': [], 'prices': []}
        if _upstream_blocked('coingecko'):
            return jsonify(stale if stale is not None else empty)
        try:
            interval = 'hourly' if days == '1' else 'daily'
            url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart?vs_currency=usd&days={days}&interval={interval}"
            res = requests.get(url, headers=COINGECKO_HEADERS, timeout=10).json()
            # Hata/limit JSON'u ({"status": {...}}) 'prices' içermez: boş grafik cache'e YAZILMAZ
            if not isinstance(res, dict) or not res.get('prices'):
                print(f"[get_chart_data] Beklenmeyen CoinGecko yanıtı ({coin_id}, {days}): {res}")
                raise ValueError("CoinGecko yanıtında 'prices' yok")

            labels, prices = [], []
            for item in res.get('prices', []):
                dt = datetime.fromtimestamp(item[0] / 1000)
                labels.append(dt.strftime('%H:%M') if days == '1' else dt.strftime('%d %b'))
                prices.append(round(item[1], 2))

            chart_data = {'labels': labels, 'prices': prices}
            chart_cache[cache_key] = (chart_data, datetime.now())
            _upstream_ok('coingecko')
            return jsonify(chart_data)
        except Exception as e:
            print(f"[get_chart_data] API hatası: {e}")
            _upstream_failed('coingecko')
            return jsonify(stale if stale is not None else empty)


@app.route('/robots.txt')
def robots():
    content = """User-agent: *
Allow: /
Sitemap: {}sitemap.xml
""".format(request.url_root)
    return Response(content, mimetype='text/plain')


@app.route('/ads.txt')
def ads_txt():
    # NOT: Google AdSense'in beklediği doğrulama dosyası. "pub-..." numarası
    # AdSense kodundaki (ca-pub-4409199669777905) numarayla aynı olmalı.
    content = "google.com, pub-4409199669777905, DIRECT, f08c47fec0942fa0\n"
    return Response(content, mimetype='text/plain')


@app.route('/sitemap.xml')
def sitemap():
    # NOT: /markets?coin=xxx gibi query-string URL'ler kasıtlı olarak
    # sitemap'e eklenmiyor - bunlar aynı sayfanın kopyaları (duplicate
    # content) olarak görülür ve SEO'ya zarar verir. Coin'e özel gerçek
    # içerik sayfaları (örn. /tr/markets/bitcoin) oluşturduğunuzda
    # onları buraya ayrı route olarak ekleyin.
    routes = [
        {'path': '', 'changefreq': 'always', 'priority': '1.0'},
        {'path': 'markets', 'changefreq': 'hourly', 'priority': '0.9'},
        {'path': 'converter', 'changefreq': 'daily', 'priority': '0.8'},
        {'path': 'dca', 'changefreq': 'daily', 'priority': '0.8'},
        {'path': 'about', 'changefreq': 'monthly', 'priority': '0.4'},
        {'path': 'privacy', 'changefreq': 'yearly', 'priority': '0.2'},
        {'path': 'risk-disclaimer', 'changefreq': 'yearly', 'priority': '0.3'},
        {'path': 'contact', 'changefreq': 'yearly', 'priority': '0.3'},
    ]

    xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'

    for route in routes:
        for lang in SUPPORTED_LANGS:
            loc = f"{request.url_root}{lang}/{route['path']}"
            xml += '  <url>\n'
            xml += f'    <loc>{loc}</loc>\n'
            xml += f'    <changefreq>{route["changefreq"]}</changefreq>\n'
            xml += f'    <priority>{route["priority"]}</priority>\n'
            for alt_lang in SUPPORTED_LANGS:
                alt_loc = f"{request.url_root}{alt_lang}/{route['path']}"
                xml += f'    <xhtml:link rel="alternate" hreflang="{alt_lang}" href="{alt_loc}"/>\n'
            xml += '  </url>\n'

    xml += '</urlset>'
    return Response(xml, mimetype='application/xml')


# Neredeyse hiç değişmeyen yasal sayfalar tarayıcıda 1 saat önbelleğe alınır (fiyat sayfalarına dokunulmaz)
CACHEABLE_ENDPOINTS = {'about', 'privacy', 'risk_disclaimer', 'contact'}


@app.after_request
def add_cache_headers(response):
    if request.endpoint in CACHEABLE_ENDPOINTS and response.status_code == 200:
        response.headers.setdefault('Cache-Control', 'public, max-age=3600')
    return response


# ---------------------------------------------------------------------------
# KEEP-ALIVE: Render'ın ücretsiz planı 15 dakika dış trafik gelmezse siteyi
# uyutuyor (uyanması ~1 dakika sürüyor, uyurken robots.txt'e Render kendisi
# "hepsini engelle" cevabı veriyor - Googlebot/AdSense tarayıcısı için kötü).
# Aşağıdaki kod, siteyi 14 dakikada bir kendi /health adresine istek atarak
# uyanık tutar.
#
# ÖNEMLİ: Ping, ana sayfaya DEĞİL /health'e gider. Ana sayfaya gitseydi her
# ping CoinGecko'ya istek attırır ve aylık 10.000'lik krediyi boşuna harcardı.
# ---------------------------------------------------------------------------
@app.route('/health')
def health():
    return Response('ok', mimetype='text/plain')


KEEP_ALIVE_INTERVAL_SECONDS = 14 * 60
_keep_alive_started = False

# Türkiye 2016'dan beri sabit UTC+3 kullanıyor (yaz saati uygulaması yok),
# bu yüzden ek bir saat dilimi kütüphanesine gerek kalmadan hesaplanır.
# Render sunucuları UTC'de çalışır, sessiz saatler ise TÜRKİYE saatine göredir.
TURKEY_TZ = timezone(timedelta(hours=3))


def _env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _keep_alive_enabled():
    # Render'da KEEP_ALIVE_ENABLED=false yazıp deploy etmeden keep-alive'ı
    # kapatabilirsiniz (ücretsiz saat kotası yetmezse acil durum anahtarı).
    value = os.environ.get('KEEP_ALIVE_ENABLED', 'true').strip().lower()
    return value not in ('false', '0', 'no', 'off')


def _in_quiet_window(now=None):
    """
    Gece sessiz saatlerinde (varsayılan 01:00-07:00, Türkiye saati) ping
    atılmaz; site uykuya dalar ve ücretsiz saat tüketmez.
    KEEP_ALIVE_QUIET_START ve KEEP_ALIVE_QUIET_END ile saatleri değiştirebilir,
    ikisini aynı değere (örn. 0 ve 0) ayarlayarak sessiz saati kapatabilirsiniz.
    """
    start = _env_int('KEEP_ALIVE_QUIET_START', 1)
    end = _env_int('KEEP_ALIVE_QUIET_END', 7)
    if start == end:
        return False
    hour = (now or datetime.now(TURKEY_TZ)).hour
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end  # gece yarısını aşan aralık (örn. 22-06)


def _keep_alive_loop(base_url):
    health_url = base_url.rstrip('/') + '/health'
    print(f"[keep_alive] Başlatıldı: {health_url} adresi her {KEEP_ALIVE_INTERVAL_SECONDS // 60} dakikada bir çağrılacak")
    headers = {'User-Agent': 'KryptoPanel-KeepAlive/1.0'}
    while True:
        time.sleep(KEEP_ALIVE_INTERVAL_SECONDS)
        if _in_quiet_window():
            print("[keep_alive] sessiz saat (Türkiye saati), ping atlandı")
            continue
        try:
            response = requests.get(health_url, headers=headers, timeout=30)
            print(f"[keep_alive] ping -> {response.status_code}")
        except Exception as e:
            print(f"[keep_alive] ping hatası: {e}")


def start_keep_alive():
    """
    Sadece Render'da (RENDER_EXTERNAL_URL otomatik tanımlı) ya da elle
    KEEP_ALIVE_URL ayarlandığında çalışır. Kendi bilgisayarınızda bu
    değişkenler olmadığı için hiçbir şey başlatmaz.
    """
    global _keep_alive_started
    if _keep_alive_started:
        return
    base_url = os.environ.get('KEEP_ALIVE_URL') or os.environ.get('RENDER_EXTERNAL_URL')
    if not base_url:
        return
    if not _keep_alive_enabled():
        print("[keep_alive] KEEP_ALIVE_ENABLED=false olduğu için devre dışı")
        return
    _keep_alive_started = True
    threading.Thread(target=_keep_alive_loop, args=(base_url,), daemon=True).start()


start_keep_alive()


if __name__ == '__main__':
    # NOT: debug modu artık ortam değişkeninden okunuyor, varsayılan KAPALI.
    # Yayında (production) FLASK_DEBUG ayarlamayın / False bırakın - debug=True
    # açıkken bir hata oluşursa ziyaretçiye sunucu dosya yollarını ve kodu
    # gösterebilir, hatta bazı durumlarda çalıştırılabilir bir konsol sunar.
    # Gerçek yayın için de bu satırı hiç kullanmayın; onun yerine Gunicorn/
    # Waitress gibi bir WSGI sunucusuyla çalıştırın (örn: gunicorn app:app).
    debug_mode = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(debug=debug_mode)