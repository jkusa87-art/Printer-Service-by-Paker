"""Microsoft Edge WebView2 – składnik Windows, w którym rysowane jest okno programu.
Windows 11 ma go zawsze, Windows 10 nie zawsze. Bez niego pywebview użyłby starego silnika Internet Explorera
i okno nie działałoby poprawnie, dlatego doinstalowujemy go, zanim powstanie."""
import ctypes
import os
import subprocess
import tempfile
import urllib.request
import webbrowser

ADRES = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"
STRONA = "https://developer.microsoft.com/microsoft-edge/webview2/#download"
KLUCZ = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
JEZYKI = {0x15: "pl", 0x07: "de", 0x0C: "fr", 0x0A: "es", 0x10: "it", 0x16: "pt", 0x13: "nl",
          0x05: "cs", 0x1B: "sk", 0x22: "uk", 0x19: "ru", 0x1F: "tr", 0x04: "zh"}
BRAK = {
    "pl": "Do działania programu potrzebny jest darmowy składnik Windows – Microsoft Edge WebView2, którego brakuje na tym komputerze.\n\nKliknij OK, aby pobrać go od Microsoftu i zainstalować. Zaraz potem program się uruchomi.",
    "en": "To run, this program needs a free Windows component, Microsoft Edge WebView2, which is missing on this computer.\n\nClick OK to download it from Microsoft and install it. The program will start right after.",
    "de": "Dieses Programm benötigt die kostenlose Windows-Komponente Microsoft Edge WebView2, die auf diesem Computer fehlt.\n\nKlicken Sie auf OK, um sie von Microsoft herunterzuladen und zu installieren. Danach startet das Programm.",
    "fr": "Ce programme a besoin du composant Windows gratuit Microsoft Edge WebView2, absent de cet ordinateur.\n\nCliquez sur OK pour le télécharger depuis Microsoft et l’installer. Le programme démarrera ensuite.",
    "es": "Este programa necesita el componente gratuito de Windows Microsoft Edge WebView2, que falta en este equipo.\n\nHaz clic en Aceptar para descargarlo de Microsoft e instalarlo. Después se abrirá el programa.",
    "it": "Questo programma richiede il componente gratuito di Windows Microsoft Edge WebView2, assente su questo computer.\n\nFai clic su OK per scaricarlo da Microsoft e installarlo. Il programma si avvierà subito dopo.",
    "pt": "Este programa precisa do componente gratuito do Windows Microsoft Edge WebView2, que não está neste computador.\n\nClique em OK para baixá-lo da Microsoft e instalá-lo. O programa abrirá em seguida.",
    "nl": "Dit programma heeft het gratis Windows-onderdeel Microsoft Edge WebView2 nodig, dat op deze computer ontbreekt.\n\nKlik op OK om het bij Microsoft te downloaden en te installeren. Daarna start het programma.",
    "cs": "Tento program potřebuje bezplatnou součást Windows Microsoft Edge WebView2, která v tomto počítači chybí.\n\nKliknutím na OK ji stáhnete od Microsoftu a nainstalujete. Program se pak spustí.",
    "sk": "Tento program potrebuje bezplatnú súčasť Windows Microsoft Edge WebView2, ktorá v tomto počítači chýba.\n\nKliknutím na OK ju stiahnete od Microsoftu a nainštalujete. Program sa potom spustí.",
    "uk": "Для роботи програми потрібен безкоштовний компонент Windows Microsoft Edge WebView2, якого немає на цьому комп’ютері.\n\nНатисніть OK, щоб завантажити його з сайту Microsoft і встановити. Потім програма запуститься.",
    "ru": "Для работы программы нужен бесплатный компонент Windows Microsoft Edge WebView2, которого нет на этом компьютере.\n\nНажмите OK, чтобы скачать его с сайта Microsoft и установить. Затем программа запустится.",
    "tr": "Bu program, bu bilgisayarda bulunmayan ücretsiz Windows bileşeni Microsoft Edge WebView2’ye ihtiyaç duyar.\n\nMicrosoft’tan indirip kurmak için Tamam’a tıklayın. Ardından program açılır.",
    "zh": "本程序需要免费的 Windows 组件 Microsoft Edge WebView2,但此电脑上没有该组件。\n\n单击“确定”从 Microsoft 下载并安装,随后程序将启动。",
}
BLAD = {
    "pl": "Nie udało się zainstalować składnika WebView2. Sprawdź połączenie z internetem i uruchom program ponownie.\n\nKliknij OK, aby otworzyć stronę Microsoftu, z której można go pobrać.",
    "en": "The WebView2 component could not be installed. Check your internet connection and start the program again.\n\nClick OK to open the Microsoft page where you can download it.",
    "de": "WebView2 konnte nicht installiert werden. Prüfen Sie die Internetverbindung und starten Sie das Programm erneut.\n\nMit OK öffnen Sie die Downloadseite von Microsoft.",
    "fr": "Impossible d’installer WebView2. Vérifiez la connexion Internet et relancez le programme.\n\nCliquez sur OK pour ouvrir la page de téléchargement de Microsoft.",
    "es": "No se pudo instalar WebView2. Comprueba la conexión a Internet y vuelve a abrir el programa.\n\nHaz clic en Aceptar para abrir la página de descarga de Microsoft.",
    "it": "Impossibile installare WebView2. Controlla la connessione a Internet e riavvia il programma.\n\nFai clic su OK per aprire la pagina di download di Microsoft.",
    "pt": "Não foi possível instalar o WebView2. Verifique a conexão com a Internet e abra o programa novamente.\n\nClique em OK para abrir a página de download da Microsoft.",
    "nl": "WebView2 kon niet worden geïnstalleerd. Controleer de internetverbinding en start het programma opnieuw.\n\nKlik op OK om de downloadpagina van Microsoft te openen.",
    "cs": "WebView2 se nepodařilo nainstalovat. Zkontrolujte připojení k internetu a spusťte program znovu.\n\nKliknutím na OK otevřete stránku Microsoftu ke stažení.",
    "sk": "WebView2 sa nepodarilo nainštalovať. Skontrolujte pripojenie na internet a spustite program znova.\n\nKliknutím na OK otvoríte stránku Microsoftu na stiahnutie.",
    "uk": "Не вдалося встановити WebView2. Перевірте підключення до інтернету й запустіть програму знову.\n\nНатисніть OK, щоб відкрити сторінку завантаження Microsoft.",
    "ru": "Не удалось установить WebView2. Проверьте подключение к интернету и запустите программу снова.\n\nНажмите OK, чтобы открыть страницу загрузки Microsoft.",
    "tr": "WebView2 kurulamadı. İnternet bağlantısını denetleyip programı yeniden başlatın.\n\nMicrosoft indirme sayfasını açmak için Tamam’a tıklayın.",
    "zh": "无法安装 WebView2。请检查网络连接并重新启动程序。\n\n单击“确定”打开 Microsoft 下载页面。",
}


def jest():
    import winreg
    for galaz, sciezka in ((winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\WOW6432Node\\" + KLUCZ), (winreg.HKEY_CURRENT_USER, "Software\\" + KLUCZ)):
        try:
            with winreg.OpenKey(galaz, sciezka) as k:
                if winreg.QueryValueEx(k, "pv")[0] not in ("", "0.0.0.0"):
                    return True
        except OSError:
            pass
    return False


def zapewnij():
    """True, gdy składnik jest albo właśnie został zainstalowany."""
    if jest():
        return True
    jezyk = JEZYKI.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")
    okno = lambda tekst, styl: ctypes.windll.user32.MessageBoxW(None, tekst, "Printer Service by Paker", styl | 0x10001) == 1
    if not okno(BRAK[jezyk], 0x40):
        return False
    try:
        with tempfile.TemporaryDirectory(prefix="PakerPrinterService-webview2-") as t:
            plik = os.path.join(t, "MicrosoftEdgeWebview2Setup.exe")
            with urllib.request.urlopen(ADRES, timeout=60) as z, open(plik, "wb") as f:
                f.write(z.read())
            subprocess.run([plik, "/install"], cwd=t, check=False)
    except OSError:
        pass
    if jest():
        return True
    if okno(BLAD[jezyk], 0x10):
        webbrowser.open(STRONA)
    return False
