from flask import Flask, render_template, jsonify, request, redirect, Response, abort
from flask_compress import Compress
from werkzeug.middleware.proxy_fix import ProxyFix
from urllib.parse import urlparse
from coin_icons import ICON_SVGS
from guides import GUIDES, GUIDES_EN
import requests
import os
import re
import json
import time
import threading
from datetime import datetime, timedelta, timezone

app = Flask(__name__)
# Render reverse proxy arkasında X-Forwarded-Proto/Host başlıklarını doğru okuyup
# canonical, hreflang ve sitemap URL'lerinin daima https:// üretmesini sağlar.
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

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


@app.template_filter('format_compact')
def format_compact(value):
    """Büyük piyasa sayılarını kısa editoryal biçime çevirir (örn. 2.48T, 84.2B, 420.5M)."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "0"
    abs_num = abs(num)
    if abs_num >= 1_000_000_000_000:
        return f"{num / 1_000_000_000_000:.2f}T"
    if abs_num >= 1_000_000_000:
        return f"{num / 1_000_000_000:.1f}B"
    if abs_num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M"
    return f"{num:,.0f}"

# NOT: CoinMarketCap gibi bazı ücretsiz API'ler, User-Agent başlığı olmayan
# istekleri (özellikle Render/Heroku gibi paylaşılan bulut IP'lerinden
# gelenleri) şüpheli/bot trafiği sayıp engelleyebiliyor. Bu yüzden tüm
# dış API isteklerinde standart bir tarayıcı User-Agent'ı gönderiyoruz.
HTTP_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (compatible; KryptoPanel/1.0; +https://kryptopanel.onrender.com)'
}

# VERİ KAYNAĞI: CoinMarketCap API, ücretsiz "Basic" plan (ticari kullanım hakkı dahil, ayda 15.000 kredi).
# Anahtar pro.coinmarketcap.com adresinden ücretsiz alınır ve Render > Environment bölümüne CMC_API_KEY
# adıyla eklenir. Anahtar SADECE CoinMarketCap isteklerine gönderilir (başka servislere sızmaz).
CMC_API_KEY = os.environ.get('CMC_API_KEY', '').strip()
CMC_BASE_URL = 'https://pro-api.coinmarketcap.com'
CMC_HEADERS = dict(HTTP_HEADERS, Accept='application/json')
if CMC_API_KEY:
    CMC_HEADERS['X-CMC_PRO_API_KEY'] = CMC_API_KEY

SUPPORTED_LANGS = ['tr', 'en']
DEFAULT_LANG = 'tr'

# 'cmc_id': CoinMarketCap kimliği. Dönen 'symbol' ile karşılaştırılır; uyuşmazsa o coin atlanır ve log'a uyarı yazılır.
# Anahtarlar (bitcoin, avalanche-2 ...) sitenin kendi iç adlarıdır (URL'lerde kullanılır), değiştirilmedi.
SUPPORTED_COINS = {
    'bitcoin': {'name': 'Bitcoin', 'symbol': 'BTC', 'cmc_id': 1},
    'ethereum': {'name': 'Ethereum', 'symbol': 'ETH', 'cmc_id': 1027},
    'binancecoin': {'name': 'BNB', 'symbol': 'BNB', 'cmc_id': 1839},
    'solana': {'name': 'Solana', 'symbol': 'SOL', 'cmc_id': 5426},
    'ripple': {'name': 'Ripple', 'symbol': 'XRP', 'cmc_id': 52},
    'dogecoin': {'name': 'Dogecoin', 'symbol': 'DOGE', 'cmc_id': 74},
    'cardano': {'name': 'Cardano', 'symbol': 'ADA', 'cmc_id': 2010},
    'avalanche-2': {'name': 'Avalanche', 'symbol': 'AVAX', 'cmc_id': 5805},
    'chainlink': {'name': 'Chainlink', 'symbol': 'LINK', 'cmc_id': 1975},
    'polkadot': {'name': 'Polkadot', 'symbol': 'DOT', 'cmc_id': 6636},
    'matic-network': {'name': 'Polygon', 'symbol': 'MATIC', 'cmc_id': 3890, 'aliases': ('POL',)},
    'shiba-inu': {'name': 'Shiba Inu', 'symbol': 'SHIB', 'cmc_id': 5994},
    'uniswap': {'name': 'Uniswap', 'symbol': 'UNI', 'cmc_id': 7083},
    'litecoin': {'name': 'Litecoin', 'symbol': 'LTC', 'cmc_id': 2},
    'near': {'name': 'NEAR Protocol', 'symbol': 'NEAR', 'cmc_id': 6535},
    'tether': {'name': 'Tether', 'symbol': 'USDT', 'cmc_id': 825},
    'tron': {'name': 'TRON', 'symbol': 'TRX', 'cmc_id': 1958},
    'toncoin': {'name': 'Toncoin', 'symbol': 'TON', 'cmc_id': 11419},
    'sui': {'name': 'Sui', 'symbol': 'SUI', 'cmc_id': 20947},
    'pepe': {'name': 'Pepe', 'symbol': 'PEPE', 'cmc_id': 24478},
    'bitcoin-cash': {'name': 'Bitcoin Cash', 'symbol': 'BCH', 'cmc_id': 1831},
    'stellar': {'name': 'Stellar', 'symbol': 'XLM', 'cmc_id': 512},
    'hedera': {'name': 'Hedera', 'symbol': 'HBAR', 'cmc_id': 4642},
    'arbitrum': {'name': 'Arbitrum', 'symbol': 'ARB', 'cmc_id': 11841},
    'aptos': {'name': 'Aptos', 'symbol': 'APT', 'cmc_id': 21794},
    'cosmos': {'name': 'Cosmos', 'symbol': 'ATOM', 'cmc_id': 3794},
    'filecoin': {'name': 'Filecoin', 'symbol': 'FIL', 'cmc_id': 2280},
    'vechain': {'name': 'VeChain', 'symbol': 'VET', 'cmc_id': 3077},
    'algorand': {'name': 'Algorand', 'symbol': 'ALGO', 'cmc_id': 4030},
    'render': {'name': 'Render', 'symbol': 'RENDER', 'cmc_id': 5690, 'aliases': ('RNDR',)},
}
# İkonlar kendi sunucumuzdan sunulur (/icons/btc.svg): üçüncü taraf ikon sunucusuna bağımlılık yok, daha hızlı.
for _coin in SUPPORTED_COINS.values():
    _coin['icon'] = f"/icons/{_coin['symbol'].lower()}.svg"
    _coin['icon_small'] = _coin['icon']

# --- Arayüz metinleri: base.html'deki eski i18nData objesinden taşındı ---
# Artık sunucu tarafında render ediliyor, JavaScript'e bağımlı değil.
TRANSLATIONS = {
    'tr': {
        'menu_dashboard': 'Dashboard',
        'menu_markets': 'Piyasalar',
        'menu_dca': 'DCA Hesaplayıcı',
        'menu_profit': 'Kâr Hesapla',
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
        'opt_try_to_crypto': 'TRY -> Kripto',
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
        'markets_page_description': 'En popüler 30 kripto paranın canlı USD/TRY fiyatlarını, 24 saatlik değişim oranlarını ve grafiklerini anlık olarak takip edin.',
        'markets_heading': 'Tüm Kripto Piyasaları',
        'markets_subheading': 'En popüler 30 varlığın canlı USD/TRY fiyatlarını ve 24s değişimlerini takip edin.',
        'profit_page_title': 'Kripto Kâr Zarar Hesaplama (ROI) ve Hedef Fiyat Hesaplayıcı | KryptoPanel',
        'profit_page_description': 'Bitcoin ve altcoin alım-satımında komisyon dahil net kâr/zarar (PnL), yüzde getiri (ROI) ve başabaş (break-even) fiyatını ücretsiz hesaplayın.',
        'profit_heading': 'Kripto Kâr / Zarar ve Hedef Fiyat Hesaplayıcı',
        'profit_subheading': 'Alış fiyatı, hedef satış fiyatı ve borsa komisyonuna göre net kârınızı, ROI oranınızı ve başabaş noktanızı hesaplayın.',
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
        'market_radar_sub': 'En likit paritelerde 24 saatlik spot momentum',
        'tab_gainers': 'Yükselenler',
        'tab_losers': 'Düşenler',
        'tab_trending': 'Trend',
        'title_snapshot': 'Piyasa Duyarlılığı ve Özeti',
        'snapshot_sub': 'Bileşik endeks, dominans ve likidite akışı',
        'lbl_fear_greed': 'Korku & Açgözlülük',
        'val_greed': '68 (Açgözlü)',
        'lbl_btc_dominance': 'BTC Dominansı',
        'lbl_eth_dominance': 'ETH Dominansı',
        'lbl_market_dominance': 'Piyasa Dominansı',
        'lbl_others': 'Diğerleri',
        'lbl_market_status': 'Piyasa Hacim Aktivitesi',
        'val_active': 'Yüksek Hacim',
        'quick_converter_title': 'Hızlı Dönüştürücü',
        'quick_converter_sub': 'Anlık USD veya TRY spot karşılığı',
        'quick_converter_amount_lbl': 'Miktar ve Varlık',
        'quick_converter_est_lbl': 'Tahmini Değer',
        'open_full_converter': 'Tam Dönüştürücüyü Aç',
        'tools_eyebrow': 'ARAÇLAR VE KAYNAKLAR',
        'tools_heading': 'Hesapla, Karşılaştır ve Öğren',
        'footer_tagline': 'Bağımsız kripto piyasa verileri, hesaplama araçları ve editoryal rehberler.',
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
        'menu_profit': 'Profit Calc',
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
        'opt_try_to_crypto': 'TRY -> Crypto',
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
        'markets_page_description': 'Track live USD/TRY prices, 24-hour change rates, and charts of the top 30 cryptocurrencies in real time.',
        'markets_heading': 'All Crypto Markets',
        'markets_subheading': 'Track live USD/TRY prices and 24h changes of the top 30 crypto assets.',
        'profit_page_title': 'Crypto Profit Calculator (ROI & Break-Even) | KryptoPanel',
        'profit_page_description': 'Calculate net crypto profit/loss (PnL), percentage ROI, exchange fees, and break-even price for Bitcoin and 29 major altcoins.',
        'profit_heading': 'Crypto Profit, ROI & Target Price Calculator',
        'profit_subheading': 'Estimate net profit/loss, ROI percentage, exchange fees, and break-even price for any target sell level.',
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
        'market_radar_sub': '24-hour spot momentum across top liquid pairs',
        'tab_gainers': 'Top Gainers',
        'tab_losers': 'Top Losers',
        'tab_trending': 'Trending',
        'title_snapshot': 'Market Sentiment & Snapshot',
        'snapshot_sub': 'Composite index, dominance & liquidity flow',
        'lbl_fear_greed': 'Fear & Greed',
        'val_greed': '68 (Greed)',
        'lbl_btc_dominance': 'BTC Dominance',
        'lbl_eth_dominance': 'ETH Dominance',
        'lbl_market_dominance': 'Market Dominance',
        'lbl_others': 'Others',
        'lbl_market_status': 'Market Volume Activity',
        'val_active': 'High Volume',
        'quick_converter_title': 'Quick Converter',
        'quick_converter_sub': 'Instant spot rate to USD or TRY',
        'quick_converter_amount_lbl': 'Amount & Asset',
        'quick_converter_est_lbl': 'Estimated Value',
        'open_full_converter': 'Open Full Converter',
        'tools_eyebrow': 'TOOLS & RESOURCES',
        'tools_heading': 'Calculate, Compare & Learn',
        'footer_tagline': 'Independent market telemetry, calculators, and editorial research.',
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
# Amaç: CoinMarketCap Basic planının aylık 15.000 kredisini ziyaretçi başına ~3 kat
# daha az harcamak.
PRICE_CACHE_SECONDS = 300
# Bu süreden eski fiyat 'güncellenemiyor' uyarısıyla gösterilir (en az bir yenileme kaçmış demektir)
PRICE_STALE_SECONDS = 2 * PRICE_CACHE_SECONDS + 60
chart_cache = {}
global_cache = {}
fx_cache = {}   # USD/TRY kuru (1 saat cache'lenir)
FX_CACHE_SECONDS = 3600
# Küresel veri (toplam piyasa değeri, hacim, dominans) çok yavaş değişir; 15 dakika cache'lenir.
GLOBAL_CACHE_SECONDS = 900


# --- Harici servis hata/kota geri çekilmesi (backoff) -----------------------
# CoinMarketCap hata verirse (kota bitti, 429, engel, ağ sorunu) her sayfa açılışında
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
    return {'total_market_cap': 0.0, 'total_volume': 0.0, 'btc_dominance': 0.0, 'eth_dominance': 0.0}  # veri hiç alınamadıysa UYDURMA sayı değil, sıfır


def _crypto_fallback():
    if 'data' in price_cache:
        return price_cache['data']
    return {coin: {'usd': 0.0, 'try': 0.0, 'usd_24h_change': 0.0} for coin in SUPPORTED_COINS}


# Gunicorn artık birden çok thread ile çalışıyor (gunicorn.conf.py). Cache süresi dolduğu anda aynı anda
# gelen birkaç ziyaretçi her biri CoinMarketCap'ya ayrı istek atıp krediyi katlamasın diye yenileme kilitlidir:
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


class CMCError(Exception):
    def __init__(self, message, status=0):
        super().__init__(message)
        self.status = status


def _cmc_request(path, params):
    if not CMC_API_KEY:
        raise CMCError('CMC_API_KEY tanımlı değil (Render > Environment bölümüne ekleyin)')
    resp = requests.get(CMC_BASE_URL + path, params=params, headers=CMC_HEADERS, timeout=10)
    status = getattr(resp, 'status_code', 200)
    try:
        body = resp.json()
    except Exception:
        raise CMCError(f'HTTP {status}: JSON olmayan yanıt', status)
    info = body.get('status') if isinstance(body, dict) else None
    if status != 200 or not isinstance(body, dict) or body.get('data') in (None, [], {}):
        message = info.get('error_message') if isinstance(info, dict) else None
        raise CMCError(f"HTTP {status}: {message or str(body)[:200]}", status)
    return body['data']


_cmc_working_path = {}


def _cmc_data(paths, params):
    """
    paths sırayla denenir (önce v3, uç nokta yoksa v2). Yalnızca 'uç nokta yok/geçersiz' (400/404/405)
    hatasında sıradakine geçilir; anahtar/limit hatalarında (401/403/429) gereksiz ikinci istek atılmaz.
    """
    preferred = _cmc_working_path.get(paths[0])
    order = ([preferred] if preferred else []) + [p for p in paths if p != preferred]
    error = None
    for path in order:
        try:
            data = _cmc_request(path, params)
            _cmc_working_path[paths[0]] = path
            return data
        except CMCError as e:
            error = e
            if e.status not in (400, 404, 405):
                break
    raise error


def _cmc_coins(data):
    """CMC yanıt biçimlerini (id->nesne, id->[nesne], [nesne], tek nesne) düz coin listesine çevirir."""
    if isinstance(data, dict) and 'id' in data and ('symbol' in data or 'quote' in data):
        return [data]
    items = data.values() if isinstance(data, dict) else data
    out = []
    for item in items:
        if isinstance(item, list):
            out.extend(x for x in item if isinstance(x, dict))
        elif isinstance(item, dict):
            out.append(item)
    return out


def _cmc_quote(obj, currency='USD'):
    """Bir coin/global nesnesinden istenen para birimindeki 'quote' bilgisini çıkarır (sözlük ya da liste biçimi)."""
    quote = obj.get('quote') if isinstance(obj, dict) else None
    if isinstance(quote, dict):
        if isinstance(quote.get(currency), dict):
            return quote[currency]
        if len(quote) == 1 and isinstance(next(iter(quote.values())), dict):
            return next(iter(quote.values()))
    elif isinstance(quote, list):
        for q in quote:
            if isinstance(q, dict) and currency in (q.get('symbol'), q.get('currency')):
                return q
        if len(quote) == 1 and isinstance(quote[0], dict):
            return quote[0]
    return {}


def _find_quotes(node):
    if isinstance(node, dict):
        if isinstance(node.get('quotes'), list):
            return node['quotes']
        children = node.values()
    elif isinstance(node, list):
        children = node
    else:
        return None
    for child in children:
        found = _find_quotes(child)
        if found:
            return found
    return None


def _parse_ts(value):
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000 if value > 1e11 else value, timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            return None
    return None


def _cmc_history_points(data):
    points = []
    for el in _find_quotes(data) or []:
        q = _cmc_quote(el, 'USD')
        price = q.get('price')
        ts = _parse_ts(el.get('timestamp') if isinstance(el, dict) else None) or _parse_ts(q.get('timestamp'))
        if price is not None and ts is not None:
            points.append((ts, float(price)))
    points.sort(key=lambda p: p[0])
    return points


def _fetch_global_data():
    now = datetime.now()
    if 'data' in global_cache and (now - global_cache['time']) < timedelta(seconds=GLOBAL_CACHE_SECONDS):
        return global_cache['data']
    if _upstream_blocked('cmc'):
        return _global_fallback()
    try:
        data = _cmc_data(['/v1/global-metrics/quotes/latest'], {'convert': 'USD'})
        if isinstance(data, list):
            data = data[0]
        q = _cmc_quote(data, 'USD')
        if q.get('total_market_cap') is None:
            raise ValueError("CMC yanıtında 'total_market_cap' yok")
        result = {
            'total_market_cap': float(q['total_market_cap']),
            'total_volume': float(q.get('total_volume_24h') or 0.0),
            'btc_dominance': float(data.get('btc_dominance') or 0.0),
            'eth_dominance': float(data.get('eth_dominance') or 0.0),
        }
        global_cache['data'] = result
        global_cache['time'] = now
        _upstream_ok('cmc')
        return result
    except Exception as e:
        print(f"[get_global_data] API hatası: {e}")
        _upstream_failed('cmc')
        return _global_fallback()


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
    return {'value': value, 'label': label, 'full_label': f"{value} ({label})"}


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


def _get_usd_try_rate(by_id):
    """
    USD/TRY kuru: Basic planda tek çağrıda tek para birimi dönüştürülebildiği için, 1 saatte bir BTC'nin TRY
    fiyatı ayrıca istenir ve USD fiyatına oranlanır (1 kredi/saat). TRY fiyatı = USD fiyatı x kur.
    Kur alınamazsa son bilinen kur kullanılır; hiç bilinmiyorsa 0.0 (TRY fiyatı gösterilmez).
    """
    now = datetime.now()
    if 'rate' in fx_cache and (now - fx_cache['time']) < timedelta(seconds=FX_CACHE_SECONDS):
        return fx_cache['rate']
    try:
        btc_usd = by_id[1][1]['price']
        data = _cmc_data(['/v3/cryptocurrency/quotes/latest', '/v2/cryptocurrency/quotes/latest'], {'id': '1', 'convert': 'TRY'})
        btc_try = _cmc_quote(_cmc_coins(data)[0], 'TRY')['price']
        rate = float(btc_try) / float(btc_usd)
        if not 1 < rate < 1000:
            raise ValueError(f"mantıksız USD/TRY kuru: {rate}")
        fx_cache['rate'] = rate
        fx_cache['time'] = now
        return rate
    except Exception as e:
        print(f"[usd_try_rate] kur alınamadı: {e}")
        return fx_cache.get('rate', 0.0)


def _fetch_crypto_data():
    now = datetime.now()
    if 'data' in price_cache and (now - price_cache['time']) < timedelta(seconds=PRICE_CACHE_SECONDS):
        return price_cache['data']
    if _upstream_blocked('cmc'):
        return _crypto_fallback()
    ids = ','.join(str(c['cmc_id']) for c in SUPPORTED_COINS.values())
    try:
        data = _cmc_data(['/v3/cryptocurrency/quotes/latest', '/v2/cryptocurrency/quotes/latest'], {'id': ids, 'convert': 'USD'})
        by_id = {}
        for coin in _cmc_coins(data):
            q = _cmc_quote(coin, 'USD')
            try:
                if q.get('price') is not None:
                    by_id[int(coin['id'])] = (coin, q)
            except (KeyError, TypeError, ValueError):
                continue
        if not by_id:
            raise ValueError("CMC yanıtında fiyat verisi yok")
        rate = _get_usd_try_rate(by_id)
        cleaned = {}
        for key, info in SUPPORTED_COINS.items():
            hit = by_id.get(info['cmc_id'])
            if hit:
                symbol = str(hit[0].get('symbol') or '').upper()
                if symbol and symbol != info['symbol'] and symbol not in info.get('aliases', ()):
                    print(f"[get_crypto_data] UYARI: {key} için CMC kimliği {info['cmc_id']} '{symbol}' döndürdü, '{info['symbol']}' bekleniyordu; atlandı")
                    hit = None
            if hit:
                usd = float(hit[1]['price'])
                cleaned[key] = {'usd': usd, 'try': usd * rate, 'usd_24h_change': float(hit[1].get('percent_change_24h') or 0.0)}
            else:
                cleaned[key] = {'usd': 0.0, 'try': 0.0, 'usd_24h_change': 0.0}
        price_cache['data'] = cleaned
        price_cache['time'] = now
        price_cache['ts'] = time.time()
        _upstream_ok('cmc')
        return cleaned
    except Exception as e:
        print(f"[get_crypto_data] API hatası: {e}")
        _upstream_failed('cmc')
        return _crypto_fallback()


@app.context_processor
def inject_price_status():
    """
    Fiyat verisinin ne kadar taze olduğunu şablonlara verir (_price_status.html). CoinMarketCap
    kota/hata yüzünden fiyatlar donarsa kullanıcı bunu görsün: aksi halde eski fiyatlar
    "canlı" gibi görünürdü. Saat, Türkçe sayfada Türkiye saatiyle, İngilizce sayfada UTC.
    """
    ts = price_cache.get('ts')
    lang = (request.view_args or {}).get('lang', 'tr')
    ribbon_global = global_cache.get('data')
    ad_slots = {
        'leaderboard': os.environ.get('ADSENSE_SLOT_LEADERBOARD', '').strip(),
        'inarticle': os.environ.get('ADSENSE_SLOT_INARTICLE', '').strip(),
    }
    ga_measurement_id = os.environ.get('GA_MEASUREMENT_ID', '').strip()
    if not ts:
        return {
            'price_status': {'known': False, 'stale': True, 'time': '', 'age_minutes': 0},
            'ribbon_global': ribbon_global,
            'ad_slots': ad_slots,
            'ga_measurement_id': ga_measurement_id,
        }
    age = max(0, time.time() - ts)
    if lang == 'en':
        stamp = datetime.fromtimestamp(ts, timezone.utc).strftime('%H:%M') + ' UTC'
    else:
        stamp = datetime.fromtimestamp(ts, TURKEY_TZ).strftime('%H:%M')
    return {
        'price_status': {'known': True, 'stale': age > PRICE_STALE_SECONDS, 'time': stamp, 'age_minutes': int(age // 60)},
        'ribbon_global': ribbon_global,
        'ad_slots': ad_slots,
        'ga_measurement_id': ga_measurement_id,
    }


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


@app.route('/<lang>/profit')
def profit(lang):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/profit')
    return render_template(
        'profit.html', active_page='profit', lang=lang, t=TRANSLATIONS[lang],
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


@app.route('/<lang>/coin/<coin_id>')
def coin_detail(lang, coin_id):
    if lang not in SUPPORTED_LANGS:
        return redirect(f'/{DEFAULT_LANG}/coin/{coin_id}')
    coin = SUPPORTED_COINS.get(coin_id)
    if coin is None:
        abort(404)

    crypto_data = get_crypto_data()
    price = crypto_data.get(coin_id, {'usd': 0.0, 'try': 0.0, 'usd_24h_change': 0.0})
    usd_rate = float(price.get('usd') or 0.0)
    try_rate = float(price.get('try') or 0.0)
    name, sym = coin['name'], coin['symbol']

    coin_to_fiat_rows = [
        {'qty': q, 'usd': q * usd_rate, 'try': q * try_rate}
        for q in (0.01, 0.1, 0.5, 1, 5, 10, 50, 100)
    ]

    def _fmt_qty(val):
        if val <= 0:
            return "0"
        if val >= 100:
            return f"{val:,.2f}"
        if val >= 1:
            return f"{val:,.4f}"
        return f"{val:,.6f}"

    fiat_to_coin_rows = []
    for usd_amt in (10, 50, 100, 500, 1000, 5000):
        fiat_to_coin_rows.append({
            'label': f"${usd_amt:,} USD",
            'coins': _fmt_qty(usd_amt / usd_rate) if usd_rate > 0 else "0",
        })
    if lang == 'tr':
        for try_amt in (1000, 5000, 10000, 50000, 100000):
            fiat_to_coin_rows.append({
                'label': f"₺{try_amt:,} TRY",
                'coins': _fmt_qty(try_amt / try_rate) if try_rate > 0 else "0",
            })

    if lang == 'tr':
        seo = {
            'title': f"{name} ({sym}) Fiyatı: 1 {sym} Kaç TL ve Kaç Dolar? Canlı Grafik | KryptoPanel",
            'description': f"Canlı {name} ({sym}) fiyatı, 1 {sym} kaç TL (₺{format_price(try_rate)}) ve kaç USD (${format_price(usd_rate)}) hesaplama aracı, 1G/7G/30G grafik ve hızlı dönüşüm tablosu.",
            'h1': f"{name} ({sym}) Canlı Fiyatı ve Hesaplayıcı",
            'sub': f"Anlık {name} ({sym}) USD / TRY kuru, canlı fiyat grafiği ve hızlı dönüşüm tablosu.",
        }
        faqs = [
            (f"1 {name} ({sym}) şu an kaç TL ve kaç dolar?",
             f"Güncel piyasa verilerine göre 1 {sym} yaklaşık ${format_price(usd_rate)} USD ve ₺{format_price(try_rate)} TRY seviyesindedir. Fiyatlar CoinMarketCap verileriyle periyodik olarak yenilenir."),
            (f"{name} ({sym}) fiyat grafiği hangi aralıkları gösterir?",
             f"Sayfadaki canlı grafik üzerinden {name} için son 24 saatlik (1G), 7 günlük (7G) ve 30 günlük (30G) fiyat hareketlerini, dönem içi en yüksek, en düşük ve ortalama değerleri inceleyebilirsiniz."),
            (f"{name} için kademeli alım (DCA) hesaplaması yapabilir miyim?",
             f"Evet. KryptoPanel DCA Hesaplayıcı sayfasından {name} ({sym}) seçerek farklı tarihlerdeki alımlarınızın ortalama maliyetini ve canlı kâr/zarar durumunu ücretsiz hesaplayabilirsiniz."),
        ]
    else:
        seo = {
            'title': f"{name} ({sym}) Price Today: Live {sym} to USD & TRY Converter & Chart | KryptoPanel",
            'description': f"Live {name} ({sym}) price (${format_price(usd_rate)} USD / ₺{format_price(try_rate)} TRY), interactive {sym} calculator, 1D/7D/30D price chart, and conversion table.",
            'h1': f"{name} ({sym}) Live Price & Converter",
            'sub': f"Real-time {name} ({sym}) spot rate in USD and TRY, interactive trend chart, and conversion table.",
        }
        faqs = [
            (f"What is the live price of 1 {name} ({sym}) today?",
             f"Based on live market data, 1 {sym} is trading at approximately ${format_price(usd_rate)} USD (₺{format_price(try_rate)} TRY). Rates refresh periodically using CoinMarketCap data."),
            (f"How do I convert {sym} to USD or TRY?",
             f"Enter any {sym} amount into the calculator above or use the preset chips (0.1, 0.5, 1, 10) to see the instant USD and TRY spot equivalent."),
            (f"Can I simulate a DCA strategy for {name}?",
             f"Yes. Open the KryptoPanel DCA Calculator, select {name} ({sym}), and enter your purchase entries to calculate average cost basis and live PnL."),
        ]

    base_url = request.url_root.rstrip('/')
    page_url = f"{base_url}/{lang}/coin/{coin_id}"
    ld_blocks = [
        json.dumps({
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": TRANSLATIONS[lang]['menu_dashboard'], "item": f"{base_url}/{lang}/"},
                {"@type": "ListItem", "position": 2, "name": TRANSLATIONS[lang]['menu_markets'], "item": f"{base_url}/{lang}/markets"},
                {"@type": "ListItem", "position": 3, "name": f"{name} ({sym})", "item": page_url},
            ],
        }, ensure_ascii=False),
        json.dumps({
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": f"{name} ({sym}) Converter & Price Calculator",
            "url": page_url,
            "applicationCategory": "FinanceApplication",
            "operatingSystem": "Web",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }, ensure_ascii=False),
        json.dumps({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        }, ensure_ascii=False),
    ]

    return render_template(
        'coin.html',
        active_page='markets',
        lang=lang,
        t=TRANSLATIONS[lang],
        coin_id=coin_id,
        coin=coin,
        price=price,
        crypto_data=crypto_data,
        coins_info=SUPPORTED_COINS,
        seo=seo,
        coin_to_fiat_rows=coin_to_fiat_rows,
        fiat_to_coin_rows=fiat_to_coin_rows,
        faqs=faqs,
        ld_blocks=ld_blocks,
    )


@app.route('/<lang>/news')
def news_removed(lang):
    # Haber bölümü kaldırıldı (kaynakların kullanım şartları ticari/otomatik kullanıma izin vermiyor).
    # Eski bağlantılar ve Google'ın indekslemiş olabileceği adresler ana sayfaya kalıcı (301) yönlendirilir.
    target = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG
    return redirect(f'/{target}/', code=301)


# ---------------------------------------------------------------------------
# REHBER (içerik) SAYFALARI: içerikler guides.py'de. Yalnızca Türkçe yazıldığı için /en/rehber adresleri
# Türkçe karşılığına yönlendirilir ve bu sayfalarda yanlış bir İngilizce hreflang bildirimi yapılmaz.
# ---------------------------------------------------------------------------
GUIDES_BY_SLUG = {g['slug']: g for g in GUIDES}
GUIDES_EN_BY_SLUG = {g['slug']: g for g in GUIDES_EN}
TR_TO_EN_GUIDE = {
    'dca-nedir': 'what-is-dca',
    'kripto-para-nedir': 'what-is-cryptocurrency',
    'bitcoin-nedir': 'what-is-bitcoin',
    'kripto-kar-zarar-hesaplama': 'how-to-calculate-crypto-profit-and-loss',
    'bitcoin-dominansi-ve-korku-endeksi': 'bitcoin-dominance-and-fear-greed-index',
}
EN_TO_TR_GUIDE = {v: k for k, v in TR_TO_EN_GUIDE.items()}
TR_MONTHS = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
EN_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def _tr_date(iso):
    year, month, day = (int(x) for x in iso.split('-'))
    return f"{day} {TR_MONTHS[month - 1]} {year}"


def _en_date(iso):
    year, month, day = (int(x) for x in iso.split('-'))
    return f"{EN_MONTHS[month - 1]} {day}, {year}"


def _plain_text(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


def _guide_minutes(guide):
    text = _plain_text(guide['body']) + ' ' + ' '.join(q + ' ' + _plain_text(a) for q, a in guide.get('faq', []))
    return max(1, round(len(text.split()) / 200))


def _guide_jsonld(guide, url, lang='tr'):
    """Arama motorları için Article ve (varsa) FAQPage yapılandırılmış verisi."""
    blocks = [{
        "@context": "https://schema.org", "@type": "Article", "headline": guide['title'], "description": guide['description'],
        "inLanguage": lang, "datePublished": guide['published'], "dateModified": guide['updated'], "mainEntityOfPage": url,
        "author": {"@type": "Organization", "name": "KryptoPanel"}, "publisher": {"@type": "Organization", "name": "KryptoPanel"},
    }]
    if guide.get('faq'):
        blocks.append({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": _plain_text(a)}} for q, a in guide['faq']],
        })
    return [json.dumps(b, ensure_ascii=False) for b in blocks]


@app.route('/tr/rehber')
def guides_index():
    guides = [dict(g, minutes=_guide_minutes(g)) for g in GUIDES]
    return render_template(
        'guides_index.html', active_page='guide', lang='tr', t=TRANSLATIONS['tr'],
        alt_urls={'tr': '/tr/rehber', 'en': '/en/guides'}, guides=guides
    )


@app.route('/tr/rehber/<slug>')
def guide_page(slug):
    guide = GUIDES_BY_SLUG.get(slug)
    if guide is None:
        abort(404)
    toc = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', guide['body'])
    if guide.get('faq'):
        toc.append(('sss', 'Sık sorulan sorular'))
    url = request.url_root.rstrip('/') + request.path
    en_slug = TR_TO_EN_GUIDE.get(slug)
    alt_urls = {'tr': f'/tr/rehber/{slug}', 'en': f'/en/guides/{en_slug}'} if en_slug else None
    return render_template(
        'guide.html', active_page='guide', lang='tr', t=TRANSLATIONS['tr'],
        tr_only=(alt_urls is None), alt_urls=alt_urls, guide=guide, toc=toc,
        minutes=_guide_minutes(guide), updated_human=_tr_date(guide['updated']), ld_blocks=_guide_jsonld(guide, url, 'tr'),
        related=[GUIDES_BY_SLUG[s] for s in guide.get('related', []) if s in GUIDES_BY_SLUG],
    )


@app.route('/en/guides')
def guides_en_index():
    guides = [dict(g, minutes=_guide_minutes(g)) for g in GUIDES_EN]
    return render_template(
        'guides_index.html', active_page='guide', lang='en', t=TRANSLATIONS['en'],
        alt_urls={'tr': '/tr/rehber', 'en': '/en/guides'}, guides=guides
    )


@app.route('/en/guides/<slug>')
def guide_en_page(slug):
    guide = GUIDES_EN_BY_SLUG.get(slug)
    if guide is None:
        abort(404)
    toc = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', guide['body'])
    if guide.get('faq'):
        toc.append(('sss', 'Frequently Asked Questions'))
    url = request.url_root.rstrip('/') + request.path
    tr_slug = EN_TO_TR_GUIDE.get(slug)
    alt_urls = {'tr': f'/tr/rehber/{tr_slug}', 'en': f'/en/guides/{slug}'} if tr_slug else None
    return render_template(
        'guide.html', active_page='guide', lang='en', t=TRANSLATIONS['en'],
        tr_only=(alt_urls is None), alt_urls=alt_urls, guide=guide, toc=toc,
        minutes=_guide_minutes(guide), updated_human=_en_date(guide['updated']), ld_blocks=_guide_jsonld(guide, url, 'en'),
        related=[GUIDES_EN_BY_SLUG[s] for s in guide.get('related', []) if s in GUIDES_EN_BY_SLUG],
    )


@app.route('/en/rehber', defaults={'slug': None})
@app.route('/en/rehber/<slug>')
def guide_en_redirect(slug):
    return redirect('/en/guides', code=301)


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
# cache anahtarı olup CoinMarketCap'ya yeni istek attırıyor, biri döngüyle çağırsa
# aylık 10.000 kredi dakikalar içinde tükenebiliyordu.
# Değer = cache süresi (saniye). 7 ve 30 günlük grafik günlük veri noktası
# kullandığı için dakikalar içinde anlamlı değişmez, uzun cache'lenir.
# Değer = cache süresi (saniye). 1G: 15 dk, 7G: 2 saat, 30G: 6 saat (30 coin'de API kredisini korur).
CHART_CACHE_SECONDS = {'1': 900, '7': 7200, '30': 21600}


CHART_RANGES = {'1': ('1h', 1), '7': ('6h', 7), '30': ('1d', 30)}   # gün -> (CMC aralığı, kaç günlük)


def _chart_cached(cache_key, days, allow_stale=False):
    entry = chart_cache.get(cache_key)
    if not entry:
        return None
    data, cached_time = entry
    if allow_stale or (datetime.now() - cached_time) < timedelta(seconds=CHART_CACHE_SECONDS[days]):
        return data
    return None


def _same_origin_request():
    """
    Grafik verisi yalnızca sitenin kendi sayfalarından istenebilir. CoinMarketCap lisansı, veriyi kendi
    API'niz üzerinden yeniden dağıtmayı yasaklıyor; bu yüzden /api/chart herkese açık bir veri API'si
    olmamalı. Tarayıcı kendi sayfamızdan fetch yaptığında Sec-Fetch-Site/Referer kendiliğinden gelir.
    """
    site = request.headers.get('Sec-Fetch-Site')
    if site:
        return site in ('same-origin', 'same-site')
    referer = request.headers.get('Referer', '')
    return bool(referer) and urlparse(referer).netloc == request.host


@app.route('/api/chart/<coin_id>')
def get_chart_data(coin_id):
    if coin_id not in SUPPORTED_COINS:
        return jsonify({'error': 'Geçersiz coin'}), 400
    days = request.args.get('days', '7')
    if days not in CHART_CACHE_SECONDS:
        return jsonify({'error': 'Geçersiz süre'}), 400
    if not _same_origin_request():
        return jsonify({'error': 'Yetkisiz'}), 403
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
        if _upstream_blocked('cmc'):
            return jsonify(stale if stale is not None else empty)
        try:
            interval, span_days = CHART_RANGES[days]
            end = int(time.time())
            params = {'id': SUPPORTED_COINS[coin_id]['cmc_id'], 'time_start': end - span_days * 86400,
                      'time_end': end, 'interval': interval, 'convert': 'USD'}
            data = _cmc_data(['/v3/cryptocurrency/quotes/historical', '/v2/cryptocurrency/quotes/historical'], params)
            points = _cmc_history_points(data)
            if not points:
                raise ValueError("CMC geçmiş yanıtında fiyat noktası yok")
            fmt = '%H:%M' if days == '1' else '%d %b'
            chart_data = {'labels': [p[0].astimezone(TURKEY_TZ).strftime(fmt) for p in points],
                          'prices': [round(p[1], 2 if p[1] >= 1 else 8) for p in points]}
            chart_cache[cache_key] = (chart_data, datetime.now())
            _upstream_ok('cmc')
            return jsonify(chart_data)
        except Exception as e:
            print(f"[get_chart_data] API hatası ({coin_id}, {days}): {e}")
            _upstream_failed('cmc')
            return jsonify(stale if stale is not None else empty)


@app.route('/icons/<symbol>.svg')
def coin_icon(symbol):
    svg = ICON_SVGS.get(symbol.lower())
    if svg is None:
        return Response('Not found', status=404, mimetype='text/plain')
    response = Response(svg, mimetype='image/svg+xml')
    response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
    return response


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
        {'path': 'profit', 'changefreq': 'daily', 'priority': '0.8'},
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
            xml += f'    <xhtml:link rel="alternate" hreflang="x-default" href="{request.url_root}tr/{route["path"]}"/>\n'
            xml += '  </url>\n'

    # 15 coin x 2 dil = 30 adet canlı fiyat & dönüştürücü SEO sayfası
    for coin_id in SUPPORTED_COINS:
        for lang in SUPPORTED_LANGS:
            loc = f"{request.url_root}{lang}/coin/{coin_id}"
            xml += '  <url>\n'
            xml += f'    <loc>{loc}</loc>\n'
            xml += '    <changefreq>hourly</changefreq>\n'
            xml += '    <priority>0.85</priority>\n'
            for alt_lang in SUPPORTED_LANGS:
                xml += f'    <xhtml:link rel="alternate" hreflang="{alt_lang}" href="{request.url_root}{alt_lang}/coin/{coin_id}"/>\n'
            xml += f'    <xhtml:link rel="alternate" hreflang="x-default" href="{request.url_root}tr/coin/{coin_id}"/>\n'
            xml += '  </url>\n'

    # Türkçe ve İngilizce rehber sayfaları (karşılıklı hreflang ile)
    xml += (f'  <url>\n    <loc>{request.url_root}tr/rehber</loc>\n    <changefreq>weekly</changefreq>\n    <priority>0.7</priority>\n'
            f'    <xhtml:link rel="alternate" hreflang="tr" href="{request.url_root}tr/rehber"/>\n'
            f'    <xhtml:link rel="alternate" hreflang="en" href="{request.url_root}en/guides"/>\n'
            f'    <xhtml:link rel="alternate" hreflang="x-default" href="{request.url_root}tr/rehber"/>\n  </url>\n')
    for g in GUIDES:
        en_slug = TR_TO_EN_GUIDE.get(g['slug'])
        alt = ''
        if en_slug:
            alt = (f'    <xhtml:link rel="alternate" hreflang="tr" href="{request.url_root}tr/rehber/{g["slug"]}"/>\n'
                   f'    <xhtml:link rel="alternate" hreflang="en" href="{request.url_root}en/guides/{en_slug}"/>\n'
                   f'    <xhtml:link rel="alternate" hreflang="x-default" href="{request.url_root}tr/rehber/{g["slug"]}"/>\n')
        xml += (f'  <url>\n    <loc>{request.url_root}tr/rehber/{g["slug"]}</loc>\n    <lastmod>{g["updated"]}</lastmod>\n'
                f'    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n{alt}  </url>\n')

    xml += (f'  <url>\n    <loc>{request.url_root}en/guides</loc>\n    <changefreq>weekly</changefreq>\n    <priority>0.7</priority>\n'
            f'    <xhtml:link rel="alternate" hreflang="tr" href="{request.url_root}tr/rehber"/>\n'
            f'    <xhtml:link rel="alternate" hreflang="en" href="{request.url_root}en/guides"/>\n'
            f'    <xhtml:link rel="alternate" hreflang="x-default" href="{request.url_root}tr/rehber"/>\n  </url>\n')
    for g in GUIDES_EN:
        tr_slug = EN_TO_TR_GUIDE.get(g['slug'])
        alt = ''
        if tr_slug:
            alt = (f'    <xhtml:link rel="alternate" hreflang="tr" href="{request.url_root}tr/rehber/{tr_slug}"/>\n'
                   f'    <xhtml:link rel="alternate" hreflang="en" href="{request.url_root}en/guides/{g["slug"]}"/>\n'
                   f'    <xhtml:link rel="alternate" hreflang="x-default" href="{request.url_root}tr/rehber/{tr_slug}"/>\n')
        xml += (f'  <url>\n    <loc>{request.url_root}en/guides/{g["slug"]}</loc>\n    <lastmod>{g["updated"]}</lastmod>\n'
                f'    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n{alt}  </url>\n')

    xml += '</urlset>'
    return Response(xml, mimetype='application/xml')


@app.errorhandler(404)
def page_not_found(e):
    lang = 'en' if request.path.startswith('/en') else 'tr'
    title = 'Sayfa Bulunamadı' if lang == 'tr' else 'Page Not Found'
    desc = (
        'Aradığınız sayfa kaldırılmış, taşınmış veya adresi yanlış yazılmış olabilir.'
        if lang == 'tr' else
        'The page you are looking for may have been moved, deleted, or the URL may be incorrect.'
    )
    return render_template(
        'error.html', active_page='', lang=lang, t=TRANSLATIONS[lang],
        is_error=True, error_code=404, error_title=title, error_desc=desc
    ), 404


@app.errorhandler(500)
def internal_server_error(e):
    lang = 'en' if request.path.startswith('/en') else 'tr'
    title = 'Geçici Sunucu Hatası' if lang == 'tr' else 'Temporary Server Error'
    desc = (
        'Beklenmeyen bir sorun oluştu. Lütfen birkaç saniye sonra tekrar deneyin.'
        if lang == 'tr' else
        'Something went wrong on our end. Please try again in a few moments.'
    )
    return render_template(
        'error.html', active_page='', lang=lang, t=TRANSLATIONS[lang],
        is_error=True, error_code=500, error_title=title, error_desc=desc
    ), 500


# Neredeyse hiç değişmeyen yasal sayfalar tarayıcıda 1 saat önbelleğe alınır (fiyat sayfalarına dokunulmaz)
CACHEABLE_ENDPOINTS = {'about', 'privacy', 'risk_disclaimer', 'contact', 'guides_index', 'guide_page', 'guides_en_index', 'guide_en_page'}


@app.after_request
def add_response_headers(response):
    if request.endpoint in CACHEABLE_ENDPOINTS and response.status_code == 200:
        response.headers.setdefault('Cache-Control', 'public, max-age=3600')
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
    response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
    response.headers.setdefault('Permissions-Policy', 'geolocation=(), microphone=(), camera=()')
    return response


# ---------------------------------------------------------------------------
# KEEP-ALIVE: Render'ın ücretsiz planı 15 dakika dış trafik gelmezse siteyi
# uyutuyor (uyanması ~1 dakika sürüyor, uyurken robots.txt'e Render kendisi
# "hepsini engelle" cevabı veriyor - Googlebot/AdSense tarayıcısı için kötü).
# Aşağıdaki kod, siteyi 14 dakikada bir kendi /health adresine istek atarak
# uyanık tutar.
#
# ÖNEMLİ: Ping, ana sayfaya DEĞİL /health'e gider. Ana sayfaya gitseydi her
# ping CoinMarketCap'ya istek attırır ve aylık 10.000'lik krediyi boşuna harcardı.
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