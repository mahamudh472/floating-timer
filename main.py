import os
import sys
import tempfile
from PySide6.QtCore import Qt, QTimer, QSettings, QPropertyAnimation, QEasingCurve, QSize
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QLineEdit, QSpinBox,
    QVBoxLayout, QHBoxLayout, QToolButton, QGraphicsOpacityEffect,
    QSystemTrayIcon, QMenu
)

APP_NAME = "FloatingTimer"
DESKTOP_FILE = "floating-timer"


def resource_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def app_icon() -> QIcon:
    icon = QIcon.fromTheme(DESKTOP_FILE)
    if icon.isNull():
        icon = QIcon(resource_path("icon.png"))
    if icon.isNull():
        icon = QIcon.fromTheme("clock")
    return icon


class TimerWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setObjectName("TimerWindow")
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NativeWindow, True)
        self.settings = QSettings("FloatingTimer", "FloatingTimer")
        self.running = False
        self.remaining = 25 * 60
        self.drag_pos = None
        self.press_pos = None
        self.is_compact = False
        self.is_hovered = False

        self.size_anim = QPropertyAnimation(self, b"size")
        self.size_anim.setDuration(220)
        self.size_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.auto_collapse_timer = QTimer(self)
        self.auto_collapse_timer.setSingleShot(True)
        self.auto_collapse_timer.timeout.connect(self.on_auto_collapse_timeout)

        self.setWindowFlags(
            Qt.Tool |
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )

        self.resize(340, 170)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame()
        self.card.setObjectName("Card")
        self.card_opacity = QGraphicsOpacityEffect(self.card)
        self.card.setGraphicsEffect(self.card_opacity)
        root_layout.addWidget(self.card)

        self.opacity_anim = QPropertyAnimation(self.card_opacity, b"opacity")
        self.opacity_anim.setDuration(150)
        self.opacity_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.task = QLineEdit()
        self.task.setPlaceholderText("Task name...")

        self.close_btn = QToolButton()
        self.close_btn.setText("✕")
        self.close_btn.clicked.connect(self.real_quit)

        self.title_widget = QWidget()
        self.title_widget.setObjectName("title_widget")
        title = QHBoxLayout(self.title_widget)
        title.setContentsMargins(0, 0, 0, 0)
        title.addWidget(self.task)
        title.addWidget(self.close_btn)

        self.time = QLabel("25:00")
        self.time.setAlignment(Qt.AlignCenter)
        self.time.setStyleSheet("font-size:46px;font-weight:700;")
        self.time.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        self.start_btn = QToolButton()
        self.start_btn.setText("▶")

        self.reset_btn = QToolButton()
        self.reset_btn.setText("⟳")

        self.compact_btn = QToolButton()
        self.compact_btn.setText("↙")
        self.compact_btn.setToolTip("Compact View")
        self.compact_btn.clicked.connect(lambda: self.set_compact_mode(True))
        self.compact_btn.hide()

        self.minutes = QSpinBox()
        self.minutes.setRange(1, 999)
        self.minutes.setSuffix(" min")
        self.minutes.setValue(25)

        self.controls_widget = QWidget()
        self.controls_widget.setObjectName("controls_widget")
        controls = QHBoxLayout(self.controls_widget)
        controls.setContentsMargins(0, 0, 0, 0)
        controls.addWidget(self.start_btn)
        controls.addWidget(self.reset_btn)
        controls.addWidget(self.compact_btn)
        controls.addStretch()
        controls.addWidget(self.minutes)

        self.main_layout = QVBoxLayout(self.card)
        self.main_layout.setContentsMargins(12,12,12,12)
        self.main_layout.addWidget(self.title_widget)
        self.main_layout.addWidget(self.time)
        self.main_layout.addWidget(self.controls_widget)

        self.card.setStyleSheet("""
        #Card {
            background:#232629;
            color:white;
            border:1px solid #4c566a;
            border-radius:14px;
        }
        #title_widget, #controls_widget {
            background: transparent;
            border: none;
        }
        QLineEdit,QSpinBox{
            background:#31363b;
            border:1px solid #555;
            border-radius:8px;
            padding:6px;
            color: white;
        }
        QToolButton{
            background:transparent;
            border:none;
            color:white;
            font-size:18px;
            min-width:28px;
            min-height:28px;
        }
        QToolButton:hover{
            background:#3b4252;
            border-radius:6px;
        }
        """)

        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)

        self.start_btn.clicked.connect(self.toggle)
        self.reset_btn.clicked.connect(self.reset)

        self.tray = QSystemTrayIcon(app_icon(), self)
        menu = QMenu()
        show = QAction("Show", self)
        quit_act = QAction("Quit", self)
        show.triggered.connect(self.show)
        quit_act.triggered.connect(self.real_quit)
        menu.addAction(show)
        menu.addSeparator()
        menu.addAction(quit_act)
        self.tray.setContextMenu(menu)
        self.tray.show()

        self.restore()

    def restore(self):
        self.task.setText(self.settings.value("task",""))
        self.minutes.setValue(int(self.settings.value("mins",25)))
        pos = self.settings.value("pos")
        if pos:
            self.move(pos)
        self.reset()

    def save(self):
        self.settings.setValue("task", self.task.text())
        self.settings.setValue("mins", self.minutes.value())
        self.settings.setValue("pos", self.pos())

    def set_compact_mode(self, compact: bool):
        self.is_compact = compact
        if self.auto_collapse_timer.isActive():
            self.auto_collapse_timer.stop()

        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)
        self.size_anim.stop()
        self.size_anim.setStartValue(self.size())

        if compact:
            self.title_widget.hide()
            self.controls_widget.hide()
            self.main_layout.setContentsMargins(6, 4, 6, 4)
            self.main_layout.setSpacing(0)
            self.time.setStyleSheet("font-size:24px;font-weight:700;")
            self.card.setStyleSheet("""
            #Card {
                background:#232629;
                color:white;
                border:1px solid #4c566a;
                border-radius:22px;
            }
            """)
            self.size_anim.setEndValue(QSize(120, 44))
        else:
            self.title_widget.show()
            self.controls_widget.show()
            self.main_layout.setContentsMargins(12, 12, 12, 12)
            self.main_layout.setSpacing(6)
            self.time.setStyleSheet("font-size:46px;font-weight:700;")
            self.card.setStyleSheet("""
            #Card {
                background:#232629;
                color:white;
                border:1px solid #4c566a;
                border-radius:14px;
            }
            #title_widget, #controls_widget {
                background: transparent;
                border: none;
            }
            QLineEdit,QSpinBox{
                background:#31363b;
                border:1px solid #555;
                border-radius:8px;
                padding:6px;
                color: white;
            }
            QToolButton{
                background:transparent;
                border:none;
                color:white;
                font-size:18px;
                min-width:28px;
                min-height:28px;
            }
            QToolButton:hover{
                background:#3b4252;
                border-radius:6px;
            }
            """)
            self.size_anim.setEndValue(QSize(340, 170))

        self.size_anim.start()
        self.update_opacity(animate=True)
        QTimer.singleShot(250, self.make_sticky)

    def update_opacity(self, animate: bool = True):
        target = 1.0
        if self.is_compact and not self.is_hovered:
            target = 0.35

        current = self.card_opacity.opacity()
        if animate:
            if abs(current - target) > 0.01:
                self.opacity_anim.stop()
                self.opacity_anim.setStartValue(current)
                self.opacity_anim.setEndValue(target)
                self.opacity_anim.start()
        else:
            self.opacity_anim.stop()
            self.card_opacity.setOpacity(target)

    def on_auto_collapse_timeout(self):
        if self.running and not self.is_compact:
            self.set_compact_mode(True)

    def enterEvent(self, event):
        super().enterEvent(event)
        self.is_hovered = True
        if self.auto_collapse_timer.isActive():
            self.auto_collapse_timer.stop()
        self.update_opacity()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.is_hovered = False
        self.update_opacity()
        if not self.is_compact and self.running:
            self.auto_collapse_timer.start(10000)

    def update_display(self):
        m,s = divmod(self.remaining,60)
        self.time.setText(f"{m:02}:{s:02}")

    def toggle(self):
        if self.running:
            self.running=False
            self.timer.stop()
            self.start_btn.setText("▶")
            self.compact_btn.hide()
            self.set_compact_mode(False)
        else:
            self.running=True
            self.timer.start(1000)
            self.start_btn.setText("⏸")
            self.compact_btn.show()
            self.set_compact_mode(True)

    def reset(self):
        self.running=False
        self.timer.stop()
        self.remaining=self.minutes.value()*60
        self.start_btn.setText("▶")
        self.compact_btn.hide()
        self.update_display()
        self.set_compact_mode(False)

    def tick(self):
        if self.remaining>0:
            self.remaining-=1
            self.update_display()
        else:
            self.timer.stop()
            self.running=False
            self.start_btn.setText("▶")
            self.compact_btn.hide()
            self.set_compact_mode(False)
            self.tray.showMessage(
                "Timer Finished",
                self.task.text() or "Time is up!"
            )

    def real_quit(self):
        self.save()
        self.tray.hide()      # Remove tray icon
        self.tray.deleteLater()
        QApplication.instance().quit()

    def closeEvent(self,event):
        self.save()
        event.accept()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.press_pos = e.globalPosition().toPoint()
            self.drag_pos = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            if not self.is_compact:
                wh = self.windowHandle()
                if wh and wh.startSystemMove():
                    e.accept()
                    return

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            if self.press_pos:
                dist = (e.globalPosition().toPoint() - self.press_pos).manhattanLength()
                if self.is_compact and dist < 5:
                    return
            wh = self.windowHandle()
            if wh and wh.startSystemMove():
                e.accept()
                return
            if self.drag_pos:
                self.move(e.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            if self.press_pos:
                dist = (e.globalPosition().toPoint() - self.press_pos).manhattanLength()
                if dist < 5 and self.is_compact:
                    self.set_compact_mode(False)
            self.drag_pos = None
            self.press_pos = None
            self.save()

    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Space:
            self.toggle()
        elif e.modifiers() & Qt.ControlModifier and e.key()==Qt.Key_R:
            self.reset()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(100, self.make_sticky)
        QTimer.singleShot(500, self.make_sticky)
        QTimer.singleShot(1500, self.make_sticky)

    def make_sticky(self):
        # 1. KDE Plasma (Wayland and X11) via KWin Scripting over D-Bus
        try:
            from PySide6.QtDBus import QDBusConnection, QDBusInterface
            bus = QDBusConnection.sessionBus()
            if bus.isConnected():
                kwin = QDBusInterface("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", bus)
                if kwin.isValid():
                    pid = os.getpid()
                    title = self.windowTitle() or "FloatingTimer"
                    script_code = f"""
                    var wins = workspace.windowList ? workspace.windowList() : workspace.clientList();
                    for (var i = 0; i < wins.length; i++) {{
                        var win = wins[i];
                        if (win.pid === {pid} || win.caption === "{title}") {{
                            win.keepAbove = true;
                            win.onAllDesktops = true;
                        }}
                    }}
                    """
                    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
                        f.write(script_code)
                        tmp_path = f.name
                    plugin_name = f"ft_sticky_{pid}"
                    reply = kwin.call("loadScript", tmp_path, plugin_name)
                    if reply and reply.arguments():
                        script_id = reply.arguments()[0]
                        # Support Plasma 6 (/Scripting/Script<id>) and Plasma 5 (/<id>)
                        script_iface = QDBusInterface("org.kde.KWin", f"/Scripting/Script{script_id}", "org.kde.kwin.Script", bus)
                        if not script_iface.isValid():
                            script_iface = QDBusInterface("org.kde.KWin", f"/{script_id}", "org.kde.kwin.Script", bus)
                        script_iface.call("run")
                        kwin.call("unloadScript", plugin_name)
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
        except Exception as e:
            print(f"Failed to update KWin window state: {e}")

        # 2. X11 / Xlib fallback (active when running under X11/XCB platform)
        if QApplication.instance().platformName() == "xcb":
            try:
                from Xlib import X, display, protocol
                d = display.Display()
                root = d.screen().root
                win_id = int(self.winId())
                window = d.create_resource_object("window", win_id)

                # Show on all virtual desktops
                desktop_atom = d.intern_atom("_NET_WM_DESKTOP")
                desktop_event = protocol.event.ClientMessage(
                    window=window,
                    client_type=desktop_atom,
                    data=(32, [0xFFFFFFFF, 2, 0, 0, 0]),
                )
                root.send_event(
                    desktop_event,
                    event_mask=X.SubstructureRedirectMask |
                               X.SubstructureNotifyMask,
                )

                # Keep above other windows
                state_atom = d.intern_atom("_NET_WM_STATE")
                above_atom = d.intern_atom("_NET_WM_STATE_ABOVE")
                above_event = protocol.event.ClientMessage(
                    window=window,
                    client_type=state_atom,
                    data=(32, [
                        1,              # _NET_WM_STATE_ADD
                        above_atom,
                        0,
                        0,
                        0
                    ]),
                )
                root.send_event(
                    above_event,
                    event_mask=X.SubstructureRedirectMask |
                               X.SubstructureNotifyMask,
                )
                d.flush()
                d.close()
            except Exception as e:
                print(f"Failed to update X11 window state: {e}")



if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName(DESKTOP_FILE)
    app.setWindowIcon(app_icon())
    w = TimerWindow()
    w.show()
    sys.exit(app.exec())
