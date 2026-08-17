
import sys
from PySide6.QtCore import Qt, QTimer, QSettings
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QSpinBox,
    QVBoxLayout, QHBoxLayout, QToolButton,
    QSystemTrayIcon, QMenu
)

class TimerWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.settings = QSettings("FloatingTimer", "FloatingTimer")
        self.running = False
        self.remaining = 25 * 60
        self.drag_pos = None

        self.setWindowFlags(
            Qt.Window |
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )

        self.resize(340, 170)

        self.task = QLineEdit()
        self.task.setPlaceholderText("Task name...")

        self.close_btn = QToolButton()
        self.close_btn.setText("✕")
        self.close_btn.clicked.connect(self.real_quit)

        title = QHBoxLayout()
        title.addWidget(self.task)
        title.addWidget(self.close_btn)

        self.time = QLabel("25:00")
        self.time.setAlignment(Qt.AlignCenter)
        self.time.setStyleSheet("font-size:46px;font-weight:700;")

        self.start_btn = QToolButton()
        self.start_btn.setText("▶")

        self.reset_btn = QToolButton()
        self.reset_btn.setText("⟳")

        self.minutes = QSpinBox()
        self.minutes.setRange(1, 999)
        self.minutes.setSuffix(" min")
        self.minutes.setValue(25)

        controls = QHBoxLayout()
        controls.addWidget(self.start_btn)
        controls.addWidget(self.reset_btn)
        controls.addStretch()
        controls.addWidget(self.minutes)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12,12,12,12)
        layout.addLayout(title)
        layout.addWidget(self.time)
        layout.addLayout(controls)

        self.setStyleSheet("""
        QWidget{
            background:#232629;
            color:white;
            border:1px solid #4c566a;
            border-radius:14px;
        }
        QLineEdit,QSpinBox{
            background:#31363b;
            border:1px solid #555;
            border-radius:8px;
            padding:6px;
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

    def update_display(self):
        m,s = divmod(self.remaining,60)
        self.time.setText(f"{m:02}:{s:02}")

    def toggle(self):
        if self.running:
            self.running=False
            self.timer.stop()
            self.start_btn.setText("▶")
        else:
            self.running=True
            self.timer.start(1000)
            self.start_btn.setText("⏸")

    def reset(self):
        self.running=False
        self.timer.stop()
        self.remaining=self.minutes.value()*60
        self.start_btn.setText("▶")
        self.update_display()

    def tick(self):
        if self.remaining>0:
            self.remaining-=1
            self.update_display()
        else:
            self.timer.stop()
            self.running=False
            self.start_btn.setText("▶")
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
            self.drag_pos=e.globalPosition().toPoint()-self.frameGeometry().topLeft()

    def mouseMoveEvent(self,e):
        if self.drag_pos and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint()-self.drag_pos)

    def mouseReleaseEvent(self,e):
        self.drag_pos=None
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
        # Try ctypes libX11 first
        try:
            import ctypes
            from ctypes.util import find_library
            x11_lib = find_library("X11")
            if x11_lib:
                x11 = ctypes.cdll.LoadLibrary(x11_lib)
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



app = QApplication(sys.argv)
w = TimerWindow()
w.show()
sys.exit(app.exec())
