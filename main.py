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
            Qt.FramelessWindowHint 
            # Qt.WindowStaysOnTopHint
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
        QTimer.singleShot(250, self.make_sticky)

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
        QTimer.singleShot(500, self.make_sticky)
        QTimer.singleShot(1500, self.make_sticky)

    def make_sticky(self):
        from Xlib import X, display, protocol

        try:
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
            print(f"Failed to update window state: {e}")



if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = TimerWindow()
    w.show()
    sys.exit(app.exec())
