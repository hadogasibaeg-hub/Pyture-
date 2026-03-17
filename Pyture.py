import os
import sys
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import QIcon, QAction
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest, QWebEngineSettings

# [설정] 시작 페이지
HOME_URL = "https://pyture-19010969-6f296.web.app/"

# 1. 우클릭 메뉴 한글화 및 리다이렉트 가로채기
class PytureWebView(QWebEngineView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.urlChanged.connect(self.check_redirect)

    def check_redirect(self, qurl):
        url_str = qurl.toString().lower()
        google_homes = ["www.google.com/", "www.google.co.kr/", "google.com/", "google.co.kr/"]
        if any(url_str.endswith(target) or url_str.endswith(target[:-1]) for target in google_homes):
            if "search?" not in url_str:
                self.setUrl(QUrl(HOME_URL))

    def contextMenuEvent(self, event):
        menu = self.page().createStandardContextMenu()
        for action in menu.actions():
            translations = {
                "Back": "뒤로 가기", "Forward": "앞으로 가기", "Reload": "새로고침",
                "Stop": "중단", "Copy": "복사", "Paste": "붙여넣기", "Select All": "전체 선택",
                "Inspect": "검사", "Open link in new tab": "새 탭에서 열기"
            }
            clean_text = action.text().replace("&", "")
            if clean_text in translations:
                action.setText(translations[clean_text])
        menu.exec(event.globalPos())

# 2. 메인 브라우저
class PytureBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pyture Browser v4.0")
        self.resize(1200, 850)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.setCentralWidget(self.tabs)

        self.setup_navbar()
        self.add_new_tab(QUrl(HOME_URL), "Pyture")

    def setup_navbar(self):
        self.navbar = QToolBar()
        self.navbar.setMovable(False)
        self.addToolBar(self.navbar)

        # 기본 버튼 (시스템 아이콘 사용)
        self.navbar.addAction(self.style().standardIcon(QStyle.SP_ArrowBack), "뒤로", lambda: self.tabs.currentWidget().back())
        self.navbar.addAction(self.style().standardIcon(QStyle.SP_ArrowForward), "앞으로", lambda: self.tabs.currentWidget().forward())
        self.navbar.addAction(self.style().standardIcon(QStyle.SP_BrowserReload), "새로고침", lambda: self.tabs.currentWidget().reload())
        self.navbar.addAction(self.style().standardIcon(QStyle.SP_DirHomeIcon), "홈", lambda: self.tabs.currentWidget().setUrl(QUrl(HOME_URL)))

        self.url_bar = QLineEdit()
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.navbar.addWidget(self.url_bar)

    def add_new_tab(self, qurl=None, label="새 탭"):
        browser = PytureWebView()
        idx = self.tabs.addTab(browser, label)
        self.tabs.setCurrentIndex(idx)
        browser.setUrl(qurl if qurl else QUrl(HOME_URL))
        browser.urlChanged.connect(lambda q: self.url_bar.setText(q.toString()) if browser == self.tabs.currentWidget() else None)
        browser.loadFinished.connect(lambda: self.tabs.setTabText(self.tabs.indexOf(browser), browser.page().title()[:12]))

    def navigate_to_url(self):
        t = self.url_bar.text()
        url = QUrl(t if "://" in t else "http://" + t) if "." in t and " " not in t else QUrl(f"https://www.google.com/search?q={t}")
        self.tabs.currentWidget().setUrl(url)

    def close_tab(self, i):
        if self.tabs.count() > 1: self.tabs.widget(i).deleteLater(); self.tabs.removeTab(i)
        else: self.tabs.currentWidget().setUrl(QUrl(HOME_URL))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("windowsvista")
    window = PytureBrowser()
    window.show()
    sys.exit(app.exec())
