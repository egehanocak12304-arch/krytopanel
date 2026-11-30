from flask import Flask, render_template, jsonify, request, redirect, Response
import requests
import feedparser
import os
import time
from collections import OrderedDict
import threading
import concurrent.futures
from datetime import datetime, timedelta, timezone
import re
from deep_translator import GoogleTranslator

app = Flask(__name__)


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

# --- Arayüz metinleri: base.html'deki eski i18nData objesinden taşındı ---
# Artık sunucu tarafında render ediliyor, JavaScript'e bağımlı değil.
TRANSLATIONS = {
    'tr': {
        'menu_dashboard': 'Dashboard',
        'menu_markets': 'Piyasalar',
        'menu_dca': 'DCA Hesaplayıcı',
        'menu_converter': 'Dönüştürücü',
        'menu_news': 'Haberler',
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
        'title_news': 'Son Dakika Kripto Haberleri',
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
        'meta_description': 'Canlı kripto para fiyatları, Bitcoin ve altcoin analizleri, piyasa radarı, DCA hesaplayıcısı ve anlık kripto haber terminali.',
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
        'news_page_title': 'Kripto Haberleri - Anlık Piyasa İstihbaratı ve Duygu Analizi | KryptoPanel',
        'news_page_description': 'Global ve yerli kripto para medyasından anlık haber akışı. Bitcoin, Ethereum ve DeFi haberleri, yapay zeka destekli piyasa duygu analiziyle.',
        'news_heading': 'Piyasa İstihbarat & Akış Terminali',
        'news_subheading': 'Küresel ve yerli finans medyasından anlık haber akışı ve yapay zeka destekli piyasa duygu analizleri.',
        'lbl_sources': 'Medya Kanalları',
        'lbl_categories': 'Sektör Kategorileri',
        'cat_all': 'Tümü',
        'cat_regulations': 'Düzenleme',
        'cat_general': 'Genel Kripto',
        'news_search_ph': 'İstihbarat ara...',
        'btn_read_source': 'Kaynağı İncele',
        'tag_bull': '🚀 Boğa',
        'tag_bear': '🔻 Ayı',
        'tag_neutral': '⚖️ Nötr',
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
        'menu_news': 'News',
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
        'title_news': 'Breaking Crypto News',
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
        'meta_description': 'Live cryptocurrency prices, Bitcoin and altcoin analysis, market radar, DCA calculator and real-time crypto news terminal.',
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
        'news_page_title': 'Crypto News - Real-Time Market Intelligence & Sentiment Analysis | KryptoPanel',
        'news_page_description': 'Real-time news feed from global and local crypto media. Bitcoin, Ethereum and DeFi news with AI-powered market sentiment analysis.',
        'news_heading': 'Market Intelligence Terminal',
        'news_subheading': 'Real-time news feeds from global & local financial media with AI market sentiment analysis.',
        'lbl_sources': 'Media Channels',
        'lbl_categories': 'Sectors',
        'cat_all': 'All',
        'cat_regulations': 'Regulations',
        'cat_general': 'General Crypto',
        'news_search_ph': 'Search intelligence...',
        'btn_read_source': 'View Source',
        'tag_bull': '🚀 Bullish',
        'tag_bear': '🔻 Bearish',
        'tag_neutral': '⚖️ Neutral',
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
news_cache = {}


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


def get_global_data():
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


def analyze_sentiment(text):
    text_lower = text.lower()
    bullish_keywords = ['surge', 'soar', 'bull', 'gain', 'high', 'rally', 'record', 'growth', 'up', 'jump', 'yükseliş', 'rekor', 'kazanç', 'artış', 'fırladı', 'zirve']
    bearish_keywords = ['drop', 'fall', 'bear', 'plummet', 'crash', 'down', 'loss', 'sink', 'düşüş', 'kayıp', 'çöküş', 'gerileme', 'düştü']

    bull_count = sum(1 for word in bullish_keywords if word in text_lower)
    bear_count = sum(1 for word in bearish_keywords if word in text_lower)

    if bull_count > bear_count:
        return 'bullish'
    elif bear_count > bull_count:
        return 'bearish'
    return 'neutral'


def _looks_like_translation_failure(translated):
    """
    deep_translator bazen Google'ın döndürdüğü bir hata sayfasını
    (rate limit / kötüye kullanım engeli) hata fırlatmadan olduğu gibi
    "çeviri" diye döndürebiliyor. Bu fonksiyon böyle şüpheli durumları
    yakalayıp orijinal metne geri dönülmesini sağlıyor.
    """
    if not translated:
        return True
    lowered = translated.lower()
    error_markers = [
        "that's an error", "that’s an error", "http error",
        "error 500", "please try again later", "that's all we know",
    ]
    return any(marker in lowered for marker in error_markers)


# --- ÇEVİRİ: önbellek + hata türüne duyarlı geri çekilme + zaman aşımı --------------
# deep_translator, Google'ın resmi API'sini DEĞİL translate.google.com/m (mobil web
# sayfası) adresini kullanır: belgelenmiş kota/garanti yoktur, Google istediği zaman
# yavaşlatabilir ya da engelleyebilir (429). Kütüphane ayrıca istek atarken ZAMAN AŞIMI
# kullanmaz, Google cevap vermezse sonsuza dek bekleyebilir.
TRANSLATION_CACHE_MAX = 3000
TRANSLATE_TIMEOUT_SECONDS = 8
_translation_cache = OrderedDict()   # orijinal metin -> Türkçe çeviri

try:
    import deep_translator.google as _dt_google

    class _RequestsWithTimeout:
        """deep_translator'ın requests.get çağrılarına varsayılan zaman aşımı ekler."""
        def __getattr__(self, name):
            return getattr(requests, name)

        def get(self, *args, **kwargs):
            kwargs.setdefault('timeout', TRANSLATE_TIMEOUT_SECONDS)
            return requests.get(*args, **kwargs)

    _dt_google.requests = _RequestsWithTimeout()
except Exception as _e:  # kütüphane yapısı değişirse site yine çalışır, sadece zaman aşımı eklenmez
    print(f"[translate] zaman aşımı yaması uygulanamadı: {_e}")


def _is_service_failure(exc):
    """Servis taraflı sorun (limit/ağ/sunucu) mu? Metne özel hatalar (örn. çeviri bulunamadı) geri çekilme tetiklemez."""
    return isinstance(exc, requests.exceptions.RequestException) or \
        type(exc).__name__ in ('TooManyRequests', 'RequestError', 'ServerException')


def translate_to_tr(text):
    if not text or text.strip() == "":
        return ""
    # Aynı metin daha önce çevrildiyse Google'a tekrar sorma (haberler yenilemeler arasında
    # çoğunlukla aynı kalır; bu, çeviri isteklerini büyük ölçüde azaltır)
    cached = _translation_cache.get(text)
    if cached is not None:
        return cached
    if _upstream_blocked('translate'):
        return text
    try:
        translated = GoogleTranslator(source='auto', target='tr').translate(text)
    except Exception as e:
        if _is_service_failure(e):
            print(f"[translate] servis hatası: {type(e).__name__}")
            _upstream_failed('translate')
        return text
    if not translated:
        return text  # bu metne özel sonuç yok; servis sorunu değil
    if _looks_like_translation_failure(translated):
        # Google hata sayfası döndürmüş: bozuk metin gösterme, orijinal metne dön
        _upstream_failed('translate')
        return text
    _upstream_ok('translate')
    _translation_cache[text] = translated
    while len(_translation_cache) > TRANSLATION_CACHE_MAX:
        _translation_cache.popitem(last=False)
    return translated


# ---------------------------------------------------------------------------
# HABERLER: arka planda yenileme (stale-while-revalidate)
# Önceden cache bitince o anki ziyaretçi 13 kaynağın çekilmesini + çeviriyi
# BEKLİYORDU (onlarca saniye sürebilir; Gunicorn 30 sn'yi aşan isteği öldürür ve tek
# işçiyle çalışırken diğer tüm ziyaretçiler de bekler). Artık ziyaretçiye hep hazır
# (cache'teki) haber verilir, yenileme ayrı bir thread'de arka planda yapılır.
# ---------------------------------------------------------------------------
NEWS_CACHE_SECONDS = 900              # haberler 15 dk taze sayılır
NEWS_RETRY_SECONDS = 120              # boş/başarısız yenilemeden sonra en erken yeniden deneme
NEWS_COLD_START_WAIT_SECONDS = 10     # cache hiç yokken ziyaretçinin en fazla bekleyeceği süre
FEED_CONNECT_TIMEOUT = 5              # tek bir haber sitesine bağlanma süresi (sn)
FEED_READ_TIMEOUT = 10                # tek bir haber sitesinden okuma süresi (sn)
NEWS_FETCH_STAGE_TIMEOUT = 20         # 13 kaynağın toplam bekleme üst sınırı (sn)
NEWS_TRANSLATE_STAGE_TIMEOUT = 90     # tüm çevirilerin toplam bekleme üst sınırı (sn)
FEED_ACCEPT = 'application/rss+xml, application/atom+xml, application/xml;q=0.9, text/xml;q=0.8, */*;q=0.5'

NEWS_SOURCES = [
    {"name": "CoinDesk", "url": "https://www.coindesk.com/arc/outboundfeeds/rss/", "lang": "en", "default_img": "https://images.unsplash.com/photo-1518770660439-4636190af475?w=800&q=80"},
    {"name": "CoinTelegraph", "url": "https://cointelegraph.com/rss", "lang": "en", "default_img": "https://images.unsplash.com/photo-1639762681485-074b7f938ba0?w=800&q=80"},
    {"name": "Decrypt", "url": "https://decrypt.co/feed", "lang": "en", "default_img": "https://images.unsplash.com/photo-1622979135225-d2ba269bc1bd?w=800&q=80"},
    {"name": "Bitcoin Magazine", "url": "https://bitcoinmagazine.com/.rss/full/", "lang": "en", "default_img": "https://images.unsplash.com/photo-1516245834210-c4c142787335?w=800&q=80"},
    {"name": "Blockworks", "url": "https://blockworks.co/feed", "lang": "en", "default_img": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=800&q=80"},
    {"name": "CryptoSlate", "url": "https://cryptoslate.com/feed/", "lang": "en", "default_img": "https://images.unsplash.com/photo-1642543492481-44e81e3914a7?w=800&q=80"},
    {"name": "The Block", "url": "https://www.theblock.co/rss.xml", "lang": "en", "default_img": "https://images.unsplash.com/photo-1639762681057-408e52192e55?w=800&q=80"},
    {"name": "NewsBTC", "url": "https://www.newsbtc.com/feed/", "lang": "en", "default_img": "https://images.unsplash.com/photo-1621416894569-0f39ed31d247?w=800&q=80"},
    {"name": "UzmanCoin", "url": "https://uzmancoin.com/feed/", "lang": "tr", "default_img": "https://images.unsplash.com/photo-1622979135225-d2ba269bc1bd?w=800&q=80"},
    {"name": "CoinTurk", "url": "https://coin-turk.com/feed", "lang": "tr", "default_img": "https://images.unsplash.com/photo-1518770660439-4636190af475?w=800&q=80"},
    {"name": "CoinKolik", "url": "https://www.coinkolik.com/feed/", "lang": "tr", "default_img": "https://images.unsplash.com/photo-1639762681485-074b7f938ba0?w=800&q=80"},
    {"name": "KoinBülteni", "url": "https://koinbulteni.com/feed", "lang": "tr", "default_img": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=800&q=80"},
    {"name": "KoinMedya", "url": "https://koinmedya.com/feed/", "lang": "tr", "default_img": "https://images.unsplash.com/photo-1642543492481-44e81e3914a7?w=800&q=80"}
]

_news_lock = threading.Lock()
_news_refreshing = False
_news_ready = threading.Event()


def _fetch_single_source(source):
    """
    Tek bir RSS kaynağını çeker. requests ile zaman aşımı uygulanır: yanıt vermeyen
    bir site artık sonsuza dek takılıp thread sızdıramaz (feedparser.parse(url)
    zaman aşımı kullanmıyordu).
    """
    try:
        resp = requests.get(source['url'], headers={**HTTP_HEADERS, 'Accept': FEED_ACCEPT},
                            timeout=(FEED_CONNECT_TIMEOUT, FEED_READ_TIMEOUT))
        if resp.status_code >= 400:
            # Sunucu ulaşılabilir ama bu User-Agent'ı reddediyor olabilir (403/406):
            # eski yöntemle (feedparser'ın kendi User-Agent'ı) bir kez daha dene.
            feed = feedparser.parse(source['url'])
        else:
            feed = feedparser.parse(resp.content)
        return source, feed.entries[:8]
    except Exception as e:
        print(f"[news] {source['name']}: çekilemedi ({e})")
        return source, []


def _build_news_item_raw(source, entry):
    """
    Bir haber girdisini ÇEVİRİ HARİÇ işler - resim, kategori, duygu analizi
    gibi hızlı işlemler burada yapılır, tam paralel çalıştırılabilir.
    Çeviri gerekiyorsa 'needs_translation' True olarak işaretlenir ve
    gerçek çeviri ayrı, sınırlı-eşzamanlı bir aşamada yapılır.
    """
    raw_title = entry.get('title', '')
    summary_raw = entry.get('summary', entry.get('description', ''))
    summary_clean = re.sub('<[^<]+?>', '', summary_raw)
    raw_summary = summary_clean[:180] + '...' if len(summary_clean) > 180 else summary_clean

    link = entry.get('link', '#')

    img_url = source['default_img']
    if 'media_content' in entry and len(entry.media_content) > 0:
        img_url = entry.media_content[0].get('url', img_url)
    elif 'media_thumbnail' in entry and len(entry.media_thumbnail) > 0:
        img_url = entry.media_thumbnail[0].get('url', img_url)
    elif 'enclosures' in entry and len(entry.enclosures) > 0:
        img_url = entry.enclosures[0].get('href', img_url)

    category = "Kripto"
    title_lower = raw_title.lower()
    if "bitcoin" in title_lower or "btc" in title_lower:
        category = "Bitcoin"
    elif "ethereum" in title_lower or "eth" in title_lower:
        category = "Ethereum"
    elif "defi" in title_lower:
        category = "DeFi"
    elif "sec" in title_lower or "düzenleme" in title_lower or "regulation" in title_lower:
        category = "Düzenleme"

    sentiment = analyze_sentiment(raw_title + " " + raw_summary)

    return {
        "title_tr": raw_title, "title_en": raw_title,
        "summary_tr": raw_summary, "summary_en": raw_summary,
        "needs_translation": source['lang'] == 'en',
        "source": source['name'],
        "time_tr": "Anlık Akış", "time_en": "Live Feed",
        "category": category, "sentiment": sentiment,
        "link": link, "image": img_url
    }


def _translate_item_in_place(item):
    """Sadece İngilizce kaynaklı haberler için Türkçe çeviriyi doldurur."""
    if item.get('needs_translation'):
        item['title_tr'] = translate_to_tr(item['title_en'])
        item['summary_tr'] = translate_to_tr(item['summary_en'])
    return item


def _build_news_data():
    """Tüm haber kaynaklarını çeker, işler ve (gerekirse) çevirir. Arka plan thread'inde çalışır."""
    started = time.time()

    # 1. AŞAMA: kaynakları aynı anda çek. 'with' KULLANILMAZ: with bloğu takılan thread'leri
    # beklerdi. Üst süre dolunca yanıt vermeyen kaynaklar atlanır.
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=13)
    futures = [executor.submit(_fetch_single_source, s) for s in NEWS_SOURCES]
    done, not_done = concurrent.futures.wait(futures, timeout=NEWS_FETCH_STAGE_TIMEOUT)
    executor.shutdown(wait=False, cancel_futures=True)
    if not_done:
        print(f"[news] {len(not_done)} kaynak zaman aşımına uğradı, atlandı")
    fetch_results = []
    for f in done:
        try:
            fetch_results.append(f.result())
        except Exception:
            pass
    order = {s['name']: i for i, s in enumerate(NEWS_SOURCES)}
    fetch_results.sort(key=lambda r: order.get(r[0]['name'], 0))

    # 2. AŞAMA: resim/kategori/duygu analizi (hızlı, sıralı yapılır, kaynak sırası korunur)
    raw_news = []
    for source, entries in fetch_results:
        for entry in entries:
            try:
                raw_news.append(_build_news_item_raw(source, entry))
            except Exception:
                continue

    # 3. AŞAMA: çeviri - Google Translate'e aşırı yüklenmemek için düşük eşzamanlılık (4)
    to_translate = [it for it in raw_news if it.get('needs_translation')]
    if to_translate:
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
        futures = [executor.submit(_translate_item_in_place, it) for it in to_translate]
        concurrent.futures.wait(futures, timeout=NEWS_TRANSLATE_STAGE_TIMEOUT)
        executor.shutdown(wait=False, cancel_futures=True)

    empty = [s['name'] for s, entries in fetch_results if not entries]
    print(f"[news] yenilendi: {len(raw_news)} haber, {time.time() - started:.1f} sn"
          + (f" | haber gelmeyen kaynaklar: {', '.join(empty)}" if empty else ""))
    return raw_news


def _refresh_news():
    global _news_refreshing
    try:
        raw = _build_news_data()
        if raw:
            news_cache['raw'] = raw
            news_cache['time'] = datetime.now()
        else:
            print("[news] yenileme boş döndü, mevcut (eski) haberler korunuyor")
    except Exception as e:
        print(f"[news] yenileme hatası: {e}")
    finally:
        _news_refreshing = False
        _news_ready.set()


def _ensure_news_fresh():
    """Cache bayatsa arka planda yenilemeyi başlatır; çağıranı ASLA beklemez."""
    global _news_refreshing
    now = datetime.now()
    if 'raw' in news_cache and (now - news_cache['time']) < timedelta(seconds=NEWS_CACHE_SECONDS):
        return
    with _news_lock:
        if _news_refreshing:
            return
        last_attempt = news_cache.get('attempt')
        if last_attempt and (now - last_attempt) < timedelta(seconds=NEWS_RETRY_SECONDS):
            return
        news_cache['attempt'] = now
        _news_refreshing = True
    threading.Thread(target=_refresh_news, daemon=True).start()


def start_news_warmup():
    """
    Sunucu açılır açılmaz haberleri arka planda hazırlar (ilk ziyaretçi beklemesin).
    Sadece Render/yayın ortamında çalışır; kendi bilgisayarınızda ilk istekte başlar.
    """
    if os.environ.get('RENDER_EXTERNAL_URL') or os.environ.get('KEEP_ALIVE_URL') \
            or os.environ.get('NEWS_WARMUP', '').lower() == 'true':
        _ensure_news_fresh()


def get_latest_news(lang='tr'):
    """
    Haberleri belirtilen dilde döndürür. Ham veri her iki dilde de tutuluyor
    (title_tr/title_en gibi); bu fonksiyon sadece istenen dile göre doğru alanı seçer.
    Cache bayatsa ESKİ haberi hemen döndürür, yenileme arka planda yapılır.
    """
    _ensure_news_fresh()
    if 'raw' not in news_cache:
        # Hiç haber yok (sunucu yeni açıldı): en fazla birkaç saniye bekle, sonra boş dön
        _news_ready.wait(timeout=NEWS_COLD_START_WAIT_SECONDS)
    raw_news = news_cache.get('raw', [])

    localized = []
    for item in raw_news:
        localized.append({
            "title": item['title_en'] if lang == 'en' else item['title_tr'],
            "summary": item['summary_en'] if lang == 'en' else item['summary_tr'],
            "source": item['source'],
            "time": item['time_en'] if lang == 'en' else item['time_tr'],
            "category": item['category'],
            "sentiment": item['sentiment'],
            "link": item['link'],
            "image": item['image'],
        })
    return localized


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
        news_list=get_latest_news(lang),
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
def news(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/news')
    return render_template(
        'news.html', active_page='news', lang=lang, t=TRANSLATIONS[lang],
        news_list=get_latest_news(lang)
    )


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
CHART_CACHE_SECONDS = {'1': 300, '7': 900, '30': 900}


@app.route('/api/chart/<coin_id>')
def get_chart_data(coin_id):
    if coin_id not in SUPPORTED_COINS:
        return jsonify({'error': 'Geçersiz coin'}), 400
    days = request.args.get('days', '7')
    if days not in CHART_CACHE_SECONDS:
        return jsonify({'error': 'Geçersiz süre'}), 400
    cache_key = f"{coin_id}_{days}"

    if cache_key in chart_cache:
        data, cached_time = chart_cache[cache_key]
        if (datetime.now() - cached_time) < timedelta(seconds=CHART_CACHE_SECONDS[days]):
            return jsonify(data)
    if _upstream_blocked('coingecko'):
        if cache_key in chart_cache:
            return jsonify(chart_cache[cache_key][0])
        return jsonify({'labels': [], 'prices': []})
    try:
        interval = 'hourly' if days == '1' else 'daily'
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart?vs_currency=usd&days={days}&interval={interval}"
        res = requests.get(url, headers=COINGECKO_HEADERS, timeout=10).json()
        # Hata/limit JSON'u ({"status": {...}}) 'prices' içermez. Önceden bu durumda
        # BOŞ grafik cache'e yazılıyor (iyi veriyi de siliyor) ve 5-15 dk boş kalıyordu.
        if not isinstance(res, dict) or not res.get('prices'):
            print(f"[get_chart_data] Beklenmeyen CoinGecko yanıtı ({coin_id}, {days}): {res}")
            raise ValueError("CoinGecko yanıtında 'prices' yok")

        labels, prices = [], []
        for item in res.get('prices', []):
            dt = datetime.fromtimestamp(item[0] / 1000)
            date_str = dt.strftime('%H:%M') if days == '1' else dt.strftime('%d %b')
            labels.append(date_str)
            prices.append(round(item[1], 2))

        chart_data = {'labels': labels, 'prices': prices}
        chart_cache[cache_key] = (chart_data, datetime.now())
        _upstream_ok('coingecko')
        return jsonify(chart_data)
    except Exception as e:
        print(f"[get_chart_data] API hatası: {e}")
        _upstream_failed('coingecko')
        if cache_key in chart_cache:
            return jsonify(chart_cache[cache_key][0])
        return jsonify({'labels': [], 'prices': []})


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
        {'path': 'news', 'changefreq': 'hourly', 'priority': '0.9'},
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
start_news_warmup()


if __name__ == '__main__':
    # NOT: debug modu artık ortam değişkeninden okunuyor, varsayılan KAPALI.
    # Yayında (production) FLASK_DEBUG ayarlamayın / False bırakın - debug=True
    # açıkken bir hata oluşursa ziyaretçiye sunucu dosya yollarını ve kodu
    # gösterebilir, hatta bazı durumlarda çalıştırılabilir bir konsol sunar.
    # Gerçek yayın için de bu satırı hiç kullanmayın; onun yerine Gunicorn/
    # Waitress gibi bir WSGI sunucusuyla çalıştırın (örn: gunicorn app:app).
    debug_mode = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(debug=debug_mode)