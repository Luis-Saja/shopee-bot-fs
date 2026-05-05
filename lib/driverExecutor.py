"""
driverExecutor.py - Versi 2 (Python 3.13 compatible)
======================================================
Perubahan utama dari versi sebelumnya:
  - HAPUS selenium-wire sepenuhnya (tidak kompatibel Python 3.13)
  - Gunakan undetected_chromedriver murni
  - Gunakan requests + cookies browser untuk panggil Shopee API
  - Parse shop_id & item_id langsung dari URL
"""

import json
import traceback
import time
import re
import inquirer
import requests

from datetime import datetime
from colorama import Fore, Style
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

import undetected_chromedriver as uc

from .utils import is_valid_url, parse_shopee_url
from lib.moduleChecker import clearConsole


# ─────────────────────────────────────────────────────────────────────────────
# Helper: cari elemen dengan banyak selector sekaligus (tahan update Shopee)
# ─────────────────────────────────────────────────────────────────────────────
def find_element_multi(driver, selectors, timeout=20):
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        for sel_type, sel_val in selectors:
            try:
                el = WebDriverWait(driver, 1.5).until(
                    EC.element_to_be_clickable((sel_type, sel_val))
                )
                return el
            except Exception as e:
                last_err = e
        time.sleep(0.3)
    raise TimeoutException(
        f"Tidak ada selector yang cocok setelah {timeout}s.\n"
        f"Selector dicoba: {selectors}\nError: {last_err}"
    )


# ─────────────────────────────────────────────────────────────────────────────
# Ambil cookies dari browser Selenium → dict untuk requests
# ─────────────────────────────────────────────────────────────────────────────
def get_cookies_dict(driver):
    return {c['name']: c['value'] for c in driver.get_cookies()}


# ─────────────────────────────────────────────────────────────────────────────
# Ambil detail item dari Shopee API langsung (tanpa seleniumwire)
# ─────────────────────────────────────────────────────────────────────────────
def fetch_item_details(url, cookies_dict):
    shop_id, item_id = parse_shopee_url(url)
    if not shop_id or not item_id:
        print(Fore.RED + '  [ Gagal parse shop_id/item_id dari URL ]')
        return None

    api_url = f'https://shopee.co.id/api/v4/pdp/get_pc?item_id={item_id}&shop_id={shop_id}'
    headers = {
        'User-Agent': (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/124.0.0.0 Safari/537.36'
        ),
        'Referer': url,
        'X-Requested-With': 'XMLHttpRequest',
    }
    try:
        resp = requests.get(api_url, cookies=cookies_dict, headers=headers, timeout=15)
        data = resp.json()
        if data.get('data'):
            return data['data']
        print(Fore.YELLOW + f'  [ API response tidak ada data: {data.get("error_msg","?") } ]')
        return None
    except Exception as e:
        print(Fore.RED + f'  [ Gagal fetch API: {e} ]')
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Cek login dengan multi-selector
# ─────────────────────────────────────────────────────────────────────────────
def check_is_logged_in(driver):
    selectors = [
        (By.CLASS_NAME,   'navbar__username'),
        (By.CSS_SELECTOR, 'div.navbar__username'),
        (By.XPATH,        '//div[contains(@class,"navbar__username")]'),
        (By.CSS_SELECTOR, 'a.navbar__link--account span'),
        (By.XPATH,        '//a[contains(@class,"navbar__link--account")]//span'),
    ]
    for sel_type, sel_val in selectors:
        try:
            el = WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((sel_type, sel_val))
            )
            return True, el.text.strip()
        except Exception:
            continue

    # Fallback: cek cookie SPC_U (ada jika sudah login)
    try:
        cookies = get_cookies_dict(driver)
        if 'SPC_U' in cookies and cookies['SPC_U'] not in ('0', '', None):
            return True, '(via cookie)'
    except Exception:
        pass

    return False, ''


# ─────────────────────────────────────────────────────────────────────────────
# Pilih variasi produk
# ─────────────────────────────────────────────────────────────────────────────
def select_variation(driver, item_details):
    try:
        variation = item_details.get('tier_variations', [])
        if not variation:
            return
        print()
        variation_selections = []
        for i, variant in enumerate(variation):
            variant_name = variant['name']
            choices = []
            for j in range(len(variant['options'])):
                stocks = variant.get('summed_stocks')
                if not stocks or stocks[j] > 0:
                    choices.append(variant['options'][j])
            if not choices:
                choices = variant['options']

            _prompt = inquirer.prompt([
                inquirer.List(f'var_{i}', message=variant_name, choices=choices)
            ])
            variation_selections.append(_prompt[f'var_{i}'])

        for variant in variation_selections:
            selectors = [
                (By.CSS_SELECTOR, f'button.product-variation[aria-label="{variant}"]'),
                (By.XPATH,        f'//button[@aria-label="{variant}"]'),
                (By.XPATH,        f'//button[contains(@class,"product-variation") and normalize-space(text())="{variant}"]'),
                (By.XPATH,        f'//div[contains(@class,"product-variation")]//button[normalize-space(text())="{variant}"]'),
            ]
            try:
                btn = find_element_multi(driver, selectors, timeout=10)
                cls = btn.get_attribute('class') or ''
                if 'product-variation--selected' not in cls:
                    driver.execute_script("arguments[0].click();", btn)
                time.sleep(0.4)
            except Exception:
                print(Fore.YELLOW + f'  [ Variasi "{variant}" tidak ditemukan, lanjut ]')
    except Exception:
        print(Fore.YELLOW + '  [ select_variation error, melanjutkan... ]')


# ─────────────────────────────────────────────────────────────────────────────
# Kumpulan selector tombol (tahan update Shopee)
# ─────────────────────────────────────────────────────────────────────────────
def buy_selectors():
    return [
        (By.CSS_SELECTOR, 'button.btn.btn-solid-primary.btn--l'),
        (By.XPATH,        '//button[contains(@class,"btn-solid-primary") and not(contains(@class,"disabled"))]'),
        (By.XPATH,        '//button[normalize-space(.)="Beli Sekarang"]'),
        (By.XPATH,        '//button[normalize-space(.)="Masukkan Keranjang"]'),
        (By.XPATH,        '//button[normalize-space(.)="Buy Now"]'),
        (By.XPATH,        '//button[normalize-space(.)="Add to Cart"]'),
        (By.XPATH,        '//div[contains(@class,"product-briefing")]//button[contains(@class,"primary")]'),
    ]

def checkout_selectors():
    return [
        (By.CSS_SELECTOR, 'button.shopee-button-solid.shopee-button-solid--primary'),
        (By.CSS_SELECTOR, 'button.shopee-button-solid--primary'),
        (By.XPATH,        '//button[contains(@class,"shopee-button-solid--primary")]'),
        (By.XPATH,        '//button[normalize-space(.)="Checkout"]'),
        (By.XPATH,        '//button[normalize-space(.)="Pesan Sekarang"]'),
        (By.XPATH,        '//div[contains(@class,"cart-checkout")]//button'),
    ]


def remove_chat_widget(driver):
    for script in [
        'var e=document.querySelector("#shopee-mini-chat-embedded"); if(e) e.remove();',
        'var e=document.querySelector(".chat-entry-bubble"); if(e) e.remove();',
        'document.querySelectorAll("[class*=\'mini-chat\']").forEach(e=>e.remove());',
    ]:
        try:
            driver.execute_script(script)
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def executeScript(**params):
    clearConsole()
    print(Fore.WHITE + '  [ Memulai Chrome automation... ]')

    url          = params['url']
    session_path = './sessions/' + params['session']

    # ── Chrome Options ──────────────────────────────────────────────────────
    opts = uc.ChromeOptions()
    opts.add_argument('--window-size=1280,720')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')
    opts.add_argument('--disable-blink-features=AutomationControlled')

    # ── Init driver ─────────────────────────────────────────────────────────
    print(Fore.YELLOW + '  [ Membuka Chrome... ]')
    driver = uc.Chrome(options=opts, use_subprocess=True, version_main=142)

    # Sembunyikan webdriver flag
    try:
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': (
                'Object.defineProperty(navigator,"webdriver",{get:()=>undefined});'
                'Object.defineProperty(navigator,"plugins",{get:()=>[1,2,3]});'
                'Object.defineProperty(navigator,"languages",{get:()=>["id-ID","id","en-US","en"]});'
            )
        })
    except Exception:
        pass

    driver.get(url)

    # ── Handle captcha Shopee (jika muncul, minta user selesaikan manual) ──
    wait_captcha = 0
    while 'verify/captcha' in driver.current_url or 'verify/ivs' in driver.current_url:
        if wait_captcha == 0:
            print()
            print(Fore.LIGHTYELLOW_EX + '  ╔══════════════════════════════════════════════════╗')
            print(Fore.LIGHTYELLOW_EX + '  ║  ⚠️  CAPTCHA SHOPEE TERDETEKSI!                  ║')
            print(Fore.LIGHTYELLOW_EX + '  ║                                                  ║')
            print(Fore.LIGHTYELLOW_EX + '  ║  Silakan selesaikan verifikasi di jendela        ║')
            print(Fore.LIGHTYELLOW_EX + '  ║  Chrome yang terbuka, lalu tekan Enter di sini.  ║')
            print(Fore.LIGHTYELLOW_EX + '  ╚══════════════════════════════════════════════════╝')
            input(Fore.GREEN + '  [ Tekan Enter setelah captcha selesai... ] ' + Style.RESET_ALL)
        wait_captcha += 1
        time.sleep(2)
        if wait_captcha > 30:
            print(Fore.RED + '  [ Timeout menunggu captcha, keluar ]')
            driver.quit()
            return

    # ── Load session ────────────────────────────────────────────────────────
    try:
        with open(session_path, 'r') as f:
            session_cookies = json.load(f)
    except Exception as e:
        print(Fore.LIGHTRED_EX + f'  [ Gagal membaca session: {e} ]')
        driver.quit()
        return

    for cookie in session_cookies:
        if cookie.get('sameSite') in ('None', 'unspecified', ''):
            cookie['sameSite'] = 'Strict'
        try:
            driver.add_cookie(cookie)
        except Exception:
            pass

    # ── Cek login ────────────────────────────────────────────────────────────
    print(Fore.YELLOW + '  [ Memeriksa login... ]')
    isLogin = False
    for attempt in range(1, 21):
        driver.refresh()
        time.sleep(7)
        logged, uname = check_is_logged_in(driver)
        if logged:
            isLogin = True
            print(Fore.GREEN + f'  [ Login berhasil sebagai: {uname} ✔️ ]')
            break
        print(Fore.LIGHTMAGENTA_EX +
              f'  [ Belum login ({attempt}/20), selesaikan captcha jika ada... ]')

    if not isLogin:
        print(Fore.LIGHTRED_EX + '  [ Gagal login, periksa file session. ]')
        driver.quit()
        return

    # ── Ambil detail item via API (pakai requests + cookies browser) ─────────
    print(Fore.CYAN + '  [ Mengambil info item dari Shopee API... ]')
    cookies_dict = get_cookies_dict(driver)
    item_details = None
    for i in range(1, 6):
        item_details = fetch_item_details(url, cookies_dict)
        if item_details:
            break
        print(Fore.YELLOW + f'  [ Percobaan {i}/5, tunggu 5 detik... ]')
        time.sleep(5)
        # Refresh cookies setelah refresh browser
        driver.refresh()
        time.sleep(5)
        cookies_dict = get_cookies_dict(driver)

    if not item_details:
        print(Fore.LIGHTRED_EX + '  [ Item tidak ditemukan. Pastikan URL benar dan sudah login. ]')
        driver.quit()
        return

    # ── Tampilkan info item ──────────────────────────────────────────────────
    item_name = item_details.get('item', {}).get('title', 'Unknown')
    shop_loc  = item_details.get('item', {}).get('shop_location', '-')
    attributes = item_details.get('item', {}).get('attributes', [])
    desc_attr = ''
    for attr in (attributes or []):
        a_name = attr.get('name', '')
        a_val  = (str(datetime.fromtimestamp(int(attr['value'])))
                  if attr.get('is_timestamp') else attr.get('value', ''))
        desc_attr += f'{Fore.YELLOW}{a_name}{Fore.WHITE}: {Fore.LIGHTRED_EX}{a_val}\n'

    # ── Flash sale / preview / normal ────────────────────────────────────────
    if item_details.get('flash_sale'):
        if item_details['flash_sale'].get('sold', 1) == 0:
            print(Fore.RED + '  [ Stok Flash Sale habis. ]')
            driver.quit()
            return
        print(Fore.BLUE + '  [ Flash Sale sudah mulai! ]')
        print(f'  {Fore.GREEN}{item_name} {Fore.WHITE}[{Fore.YELLOW}{shop_loc}{Fore.WHITE}]')
        select_variation(driver, item_details)

    elif item_details.get('flash_sale_preview'):
        start_ts   = item_details['flash_sale_preview']['start_time']
        start_time = datetime.fromtimestamp(start_ts)
        select_variation(driver, item_details)

        while True:
            now        = datetime.today()
            remaining  = start_time - now
            remain_str = str(remaining).split('.')[0]

            clearConsole()
            print(f'''
{Fore.GREEN}{item_name} {Fore.WHITE}[{Fore.YELLOW}{shop_loc}{Fore.WHITE}]

        {Fore.WHITE}Hitung Mundur : {Fore.BLUE}{remain_str}
{desc_attr}
{Fore.MAGENTA}Menunggu Flash Sale dimulai...
            ''')

            if remaining.total_seconds() <= 0:
                print(Fore.BLUE + '  [ Flash Sale Dimulai! ]')
                break
            time.sleep(0.2)

    else:
        if item_details.get('stock', 1) == 0:
            print(Fore.RED + '  [ Stok habis. ]')
            driver.quit()
            return
        print(f'  {Fore.GREEN}{item_name} {Fore.WHITE}[{Fore.YELLOW}{shop_loc}{Fore.WHITE}]')
        cont = input(Fore.YELLOW + '  Ini bukan item flash sale, lanjut beli? [Y/n] ')
        if cont.lower() != 'y':
            driver.quit()
            return
        select_variation(driver, item_details)

    # ── Klik Beli ────────────────────────────────────────────────────────────
    try:
        print(Fore.YELLOW + '  [ Mencari tombol Beli... ]')
        btn_beli = find_element_multi(driver, buy_selectors(), timeout=20)
        driver.execute_script("arguments[0].click();", btn_beli)
        print(Fore.LIGHTBLUE_EX + '  [ Tombol Beli diklik ✔️ ]')
        time.sleep(3)

        # ── Klik Checkout ──────────────────────────────────────────────────
        remove_chat_widget(driver)
        print(Fore.YELLOW + '  [ Mencari tombol Checkout... ]')
        btn_checkout = find_element_multi(driver, checkout_selectors(), timeout=20)
        driver.execute_script("arguments[0].click();", btn_checkout)
        print(Fore.BLUE + '  [ Checkout diklik ✔️ ]')
        time.sleep(3)

        print(Fore.GREEN + '  [ Selesai! Segera konfirmasi pesanan di browser. ]')

    except Exception:
        print(Fore.LIGHTRED_EX + '  [ Error saat proses beli/checkout ]\n')
        print(traceback.format_exc())

    input(f'\n  {Fore.GREEN}[ Tekan Enter untuk keluar ]{Fore.WHITE}')
    print(f'  Sampai jumpa 👋' + Style.RESET_ALL)
    try:
        driver.quit()
    except Exception:
        pass
