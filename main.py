import sys
from PySide6.QtCore import Qt, QTimer, QSettings, QPropertyAnimation, QEasingCurve, QSize
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QLineEdit, QSpinBox,
    QVBoxLayout, QHBoxLayout, QToolButton,
    QSystemTrayIcon, QMenu
)

class TimerWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setObjectName("TimerWindow")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.settings = QSettings("FloatingTimer", "FloatingTimer")
        self.running = False
        self.remaining = 25 * 60
        self.drag_pos = None
        self.press_pos = None
        self.is_compact = False
        self.is_hovered = False

        self.opacity_anim = QPropertyAnimation(self, b"windowOpacity")
        self.opacity_anim.setDuration(150)
        self.opacity_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.size_anim = QPropertyAnimation(self, b"size")
        self.size_anim.setDuration(220)
        self.size_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.auto_collapse_timer = QTimer(self)
        self.auto_collapse_timer.setSingleShot(True)
        self.auto_collapse_timer.timeout.connect(self.on_auto_collapse_timeout)

        self.setWindowFlags(
            Qt.Window |
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )

        self.resize(340, 170)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame()
        self.card.setObjectName("Card")
        root_layout.addWidget(self.card)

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

        self.tray = QSystemTrayIcon(QIcon.fromTheme("clock"), self)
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

    def update_opacity(self, animate: bool = True):
        target = 1.0
        if self.is_compact and not self.is_hovered:
            target = 0.35

        if animate:
            if abs(self.windowOpacity() - target) > 0.01:
                self.opacity_anim.stop()
                self.opacity_anim.setStartValue(self.windowOpacity())
                self.opacity_anim.setEndValue(target)
                self.opacity_anim.start()
        else:
            self.opacity_anim.stop()
            self.setWindowOpacity(target)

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

    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton:
            self.press_pos = e.globalPosition().toPoint()
            self.drag_pos = e.globalPosition().toPoint()-self.frameGeometry().topLeft()

    def mouseMoveEvent(self,e):
        if self.drag_pos and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint()-self.drag_pos)

    def mouseReleaseEvent(self,e):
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
        QTimer.singleShot(200, self.make_sticky)

    def make_sticky(self):
        win_id = int(self.winId())
        if not win_id:
            return
        # Try ctypes libX11 first
        try:
            import ctypes
            from ctypes.util import find_library
            x11_lib = find_library("X11")
            if x11_lib:
                x11 = ctypes.cdll.LoadLibrary(x11_lib)

                def handle_x_error(display, event):
                    return 0

                CMPFUNC = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
                self._x_error_handler = CMPFUNC(handle_x_error)
                x11.XSetErrorHandler(self._x_error_handler)

                display = x11.XOpenDisplay(None)
                if display:
                    net_wm_desktop = x11.XInternAtom(display, b"_NET_WM_DESKTOP", False)
                    net_wm_state = x11.XInternAtom(display, b"_NET_WM_STATE", False)
                    kde_activities = x11.XInternAtom(display, b"_KDE_NET_WM_ACTIVITIES", False)
                    state_skip = x11.XInternAtom(display, b"_NET_WM_STATE_SKIP_TASKBAR", False)
                    state_above = x11.XInternAtom(display, b"_NET_WM_STATE_ABOVE", False)
                    state_stays = x11.XInternAtom(display, b"_NET_WM_STATE_STAYS_ON_TOP", False)
                    
                    XA_CARDINAL = 6
                    XA_ATOM = 4
                    PropModeReplace = 0
                    
                    # Remove KDE Activities restriction
                    x11.XDeleteProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong]
                    x11.XDeleteProperty(display, win_id, kde_activities)

                    # Set _NET_WM_DESKTOP to -1 (sticky)
                    value_desktop = ctypes.c_uint32(0xFFFFFFFF)
                    x11.XChangeProperty.argtypes = [
                        ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong,
                        ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int
                    ]
                    x11.XChangeProperty(
                        display, win_id, net_wm_desktop, XA_CARDINAL, 32,
                        PropModeReplace, ctypes.byref(value_desktop), 1
                    )
                    
                    # Set _NET_WM_STATE to stays on top + skip taskbar
                    states = (ctypes.c_ulong * 3)(state_above, state_stays, state_skip)
                    x11.XChangeProperty(
                        display, win_id, net_wm_state, XA_ATOM, 32,
                        PropModeReplace, ctypes.byref(states), 3
                    )
                    
                    x11.XFlush(display)
                    x11.XCloseDisplay(display)
                    return
        except Exception:
            pass

        # Fallback to subprocess calls
        try:
            import subprocess
            subprocess.run(
                ["xprop", "-id", str(win_id), "-remove", "_KDE_NET_WM_ACTIVITIES"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            subprocess.run(
                ["xprop", "-id", str(win_id), "-f", "_NET_WM_DESKTOP", "32c", "-set", "_NET_WM_DESKTOP", "4294967295"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            subprocess.run(
                ["wmctrl", "-i", "-r", str(win_id), "-b", "add,sticky,skip_taskbar"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except Exception:
            pass



if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = TimerWindow()
    w.show()
    sys.exit(app.exec())
