import time
import inquirer
import json
import os
import platform

from .utils import is_valid_url
from colorama import Fore, Style
from lib.driverExecutor import executeScript


def initProgram():
    clearConsole()
    settings = readFileJson('./config/index.json')
    print(headerOutput(
        autoCheckout=settings['autoCheckout'],
        autoOrder=settings['autoOrder'],
        chromedriver=settings.get('chromedriver',''),
        session=settings['session'],
        urlTarget=settings['url'],
        options=settings['options'],
        justTitle=False
    ))


def clearConsole():
    os.system('cls' if os.name in ('nt', 'dos') else 'clear')

def readDir(path):
    return os.listdir(path)

def readFileJson(file):
    with open(file, 'r') as f:
        return json.loads(f.read())

def writeFileJson(obj, file):
    with open(file, "w") as f:
        f.write(json.dumps(obj, indent=4))

def headerOutput(autoCheckout, autoOrder, chromedriver, session, urlTarget, options=[], justTitle=True):
    s = f'''
{Fore.LIGHTBLACK_EX}==========================================================
#              {Fore.RED}Shopee Fs Bot {Fore.LIGHTBLACK_EX}- {Fore.WHITE}By MRHRTZ (v2 - Py3.13){Fore.LIGHTBLACK_EX}  #
# ====================================================== #
'''
    if not justTitle:
        s += f'''
{Fore.GREEN}Platform        :{Style.RESET_ALL} {Fore.BLUE}{platform.system()}{Style.RESET_ALL}
{Fore.GREEN}Session Name    :{Style.RESET_ALL} {(Fore.BLUE+session+Style.RESET_ALL) if session else (Fore.YELLOW+"[Pilih Session]"+Style.RESET_ALL)}
{Fore.GREEN}Shopee Item Url :{Style.RESET_ALL} {(Fore.BLUE+urlTarget+Style.RESET_ALL) if urlTarget else (Fore.YELLOW+"[Masukkan URL Flash Sale]"+Style.RESET_ALL)}
{Fore.GREEN}Auto Checkout   :{Style.RESET_ALL} {"✔️" if autoCheckout else "❌"}
'''
    return s

# checkChromeDriver tidak diperlukan lagi (uc auto-manage)
def checkChromeDriver():
    print(Fore.BLUE + '  [✔️] ChromeDriver dikelola otomatis oleh undetected-chromedriver.')
    time.sleep(1)

def menu():
    initProgram()
    _menu = inquirer.prompt([inquirer.List('main', message='Pilih menu', choices=[
        '1. START COUNTDOWN', '2. OPTIONS', '3. RESET', '4. EXIT'
    ])])
    choice = _menu['main']
    if '1' in choice:   start_countdown()
    elif '2' in choice: menu_options()
    elif '3' in choice: reset_settings()
    elif '4' in choice: print(Fore.WHITE + 'See ya 👋' + Style.RESET_ALL)

def menu_options():
    initProgram()
    _opt = inquirer.prompt([inquirer.List('opt', message='Options', choices=[
        '2.1 Select session', '2.2 Set Shopee Flashsale URL', '2.3 Back To Menu'
    ])])
    choice = _opt['opt']
    if '2.1' in choice:   select_session()
    elif '2.2' in choice: set_url()
    elif '2.3' in choice: menu()

def reset_settings():
    ans = inquirer.prompt([inquirer.Confirm('check', message='Reset semua pengaturan?')])
    if ans['check']:
        s = readFileJson('./config/index.json')
        s['session'] = ''; s['url'] = ''
        writeFileJson(s, './config/index.json')
    menu()

def set_url():
    settings = readFileJson('./config/index.json')
    ans = inquirer.prompt([inquirer.Text('url', message='Masukkan URL Flash Sale Shopee')])['url']
    if is_valid_url(ans):
        settings['url'] = ans
        writeFileJson(settings, './config/index.json')
        print(Fore.GREEN + f'  URL disimpan: {ans}')
        time.sleep(2)
        menu()
    else:
        print(Fore.RED + '  URL tidak valid!')
        set_url()

def select_session():
    sessions = [i for i in readDir('./sessions') if i.endswith('.json')]
    settings = readFileJson('./config/index.json')
    if not sessions:
        clearConsole()
        print(Fore.LIGHTRED_EX + '  [ Tidak ada session. Lihat README cara mengambil cookies. ]\n')
        input(Fore.GREEN + '[Back]')
        menu()
        return
    _s = inquirer.prompt([inquirer.List('session', message='Pilih session', choices=sessions)])
    settings['session'] = _s['session']
    writeFileJson(settings, './config/index.json')
    menu()

def start_countdown():
    settings = readFileJson('./config/index.json')
    settings['platform'] = platform.system()
    if not settings['session']:
        clearConsole()
        print(Fore.LIGHTRED_EX + '  [ Pilih session dulu di Options > 2.1 ]\n')
        input(Fore.GREEN + '[ Back ]')
        menu()
    elif not settings['url']:
        clearConsole()
        print(Fore.LIGHTRED_EX + '  [ Masukkan URL Flash Sale dulu di Options > 2.2 ]\n')
        input(Fore.GREEN + '[ Back ]')
        menu()
    else:
        executeScript(**settings)
