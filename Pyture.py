import os
import sys
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import QIcon, QPixmap, QAction
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest, QWebEngineSettings

# [환경설정] 한글 경로 호환성 및 GPU 가속 문제 방지
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu --no-sandbox"

# 설정값: 시작 페이지 및 리다이렉트 대상 주소
HOME_URL = "https://pyture-19010969-6f296.web.app/"

# 1. 커스텀 웹뷰 (한글 메뉴 + 구글 홈 가로채기 기능)
class PytureWebView(QWebEngineView):
    def __init__(self, parent=None):
        super().__init__(parent)
        # 주소가 변경될 때마다 감시하여 구글 로고 클릭 등을 가로챔
        self.urlChanged.connect(self.check_redirect)

    def check_redirect(self, qurl):
        url_str = qurl.toString().lower()
        # 구글 메인 페이지(com 또는 co.kr)로 이동하려 하면 우리 홈으로 튕겨냄
        google_homes = [
            "www.google.com/", "www.google.co.kr/",
            "google.com/", "google.co.kr/"
        ]
        if any(url_str.endswith(target) or url_str.endswith(target[:-1]) for target in google_homes):
            if "search?" not in url_str: # 검색 결과 페이지는 유지하고 메인홈만 가로챔
                self.setUrl(QUrl(HOME_URL))

    def contextMenuEvent(self, event):
        menu = self.page().createStandardContextMenu()
        actions = menu.actions()
        
        # 우클릭 메뉴 한글 매핑 리스트
        translations = {
            "Back": "뒤로 가기", "Forward": "앞으로 가기", "Reload": "새로고침",
            "Stop": "중단", "Copy": "복사", "Cut": "잘라내기", "Paste": "붙여넣기",
            "Select All": "전체 선택", "Save page as...": "페이지 저장...",
            "View page source": "페이지 소스 보기", "Inspect": "검사 (개발자 도구)",
            "Open link in new tab": "새 탭에서 링크 열기", "Copy link address": "링크 주소 복사",
            "Save link as...": "링크를 다른 이름으로 저장...", "Copy image": "이미지 복사",
            "Copy image address": "이미지 주소 복사", "Save image as...": "이미지 저장..."
        }
        
        for action in actions:
            clean_text = action.text().replace("&", "")
            if clean_text in translations:
                action.setText(translations[clean_text])
        
        menu.exec(event.globalPos())

# 2. 다운로드 관리자 (별도 팝업 창)
class DownloadManager(QProgressDialog):
    def __init__(self, request: QWebEngineDownloadRequest, parent=None):
        super().__init__("파일을 다운로드하고 있습니다...", "취소", 0, 100, parent)
        self.request = request
        self.setWindowTitle("Pyture 다운로드")
        self.setWindowModality(Qt.NonModal)
        self.resize(350, 100)
        
        self.request.receivedBytesChanged.connect(self.update_progress)
        self.request.totalBytesChanged.connect(self.update_progress)
        self.request.stateChanged.connect(self.on_state_changed)
        self.show()

    def update_progress(self):
        recv = self.request.receivedBytes()
        total = self.request.totalBytes()
        if total > 0:
            self.setValue(int(recv / total * 100))

    def on_state_changed(self, state):
        if state == QWebEngineDownloadRequest.DownloadCompleted:
            self.setLabelText("다운로드 완료!")
            QTimer.singleShot(2000, self.close)

# 3. 메인 브라우저 클래스
class PytureBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pyture Browser v4.0")
        self.resize(1200, 850)

        # 프로그램 아이콘 설정
        self.logo_file = "image_0.png"
        if os.path.exists(self.logo_file):
            self.setWindowIcon(QIcon(self.logo_file))

        # 탭 위젯 설정 (윈도우 7 클래식 스타일)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(False)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        # 탭 바 빈 곳 더블클릭 시 새 탭
        self.tabs.tabBarDoubleClicked.connect(lambda i: self.add_new_tab() if i == -1 else None)
        self.setCentralWidget(self.tabs)

        self.setup_navbar()

        # 첫 화면 실행
        self.add_new_tab(QUrl(HOME_URL), "Pyture")

    def setup_navbar(self):
        self.navbar = QToolBar("내비게이션")
        self.navbar.setMovable(False)
        self.navbar.setIconSize(QSize(18, 18))
        self.addToolBar(self.navbar)

        # 내비게이션 버튼 세트
        back_btn = QAction(self.style().standardIcon(QStyle.SP_ArrowBack), "뒤로", self)
        back_btn.triggered.connect(lambda: self.tabs.currentWidget().back())
        self.navbar.addAction(back_btn)

        fwd_btn = QAction(self.style().standardIcon(QStyle.SP_ArrowForward), "앞으로", self)
        fwd_btn.triggered.connect(lambda: self.tabs.currentWidget().forward())
        self.navbar.addAction(fwd_btn)

        reload_btn = QAction(self.style().standardIcon(QStyle.SP_BrowserReload), "새로고침", self)
        reload_btn.triggered.connect(lambda: self.tabs.currentWidget().reload())
        self.navbar.addAction(reload_btn)

        home_btn = QAction(self.style().standardIcon(QStyle.SP_DirHomeIcon), "홈", self)
        home_btn.triggered.connect(lambda: self.tabs.currentWidget().setUrl(QUrl(HOME_URL)))
        self.navbar.addAction(home_btn)

        self.navbar.addSeparator()

        # 주소창 옆 미니 로고
        if os.path.exists(self.logo_file):
            l_label = QLabel()
            l_label.setPixmap(QPixmap(self.logo_file).scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            l_label.setStyleSheet("margin: 0 5px;")
            self.navbar.addWidget(l_label)

        # 주소창
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("검색어 또는 URL 입력...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.navbar.addWidget(self.url_bar)

    def add_new_tab(self, qurl=None, label="새 탭"):
        if qurl is None:
            qurl = QUrl(HOME_URL)
            
        browser = PytureWebView()
        browser.settings().setAttribute(QWebEngineSettings.FullScreenSupportEnabled, True)
        browser.page().fullScreenRequested.connect(lambda r: r.accept())
        browser.page().profile().downloadRequested.connect(self.on_download_requested)

        idx = self.tabs.addTab(browser, label)
        self.tabs.setCurrentIndex(idx)
        browser.setUrl(qurl)

        # 주소창 및 탭 제목 실시간 동기화
        browser.urlChanged.connect(lambda q: self.url_bar.setText(q.toString()) if browser == self.tabs.currentWidget() else None)
        browser.loadFinished.connect(lambda: self.tabs.setTabText(self.tabs.indexOf(browser), browser.page().title()[:12]))

    def navigate_to_url(self):
        t = self.url_bar.text()
        if not t: return
        # 도메인 형식이면 바로 이동, 아니면 구글 검색
        if "." in t and " " not in t:
            url = QUrl(t if "://" in t else "http://" + t)
        else:
            url = QUrl(f"https://www.google.com/search?q={t}")
        self.tabs.currentWidget().setUrl(url)

    def on_download_requested(self, request):
        path, _ = QFileDialog.getSaveFileName(self, "파일 저장", request.downloadFileName())
        if path:
            info = QFileInfo(path)
            request.setDownloadDirectory(info.absolutePath())
            request.setDownloadFileName(info.fileName())
            request.accept()
            self.dl_window = DownloadManager(request, self)

    def close_tab(self, i):
        if self.tabs.count() > 1:
            w = self.tabs.widget(i)
            self.tabs.removeTab(i)
            w.deleteLater()
        else:
            # 마지막 탭은 닫지 않고 홈으로 리셋
            self.tabs.currentWidget().setUrl(QUrl(HOME_URL))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # 윈도우 7 Aero 감성 스타일 적용
    app.setStyle("windowsvista")
    
    window = PytureBrowser()
    window.show()
    sys.exit(app.exec())
