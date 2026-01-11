# src/main.py
import sys
import os
from PySide6 import QtWidgets, QtCore
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile

from api_client import get_prayer_times_by_city
from helpers import hhmm_to_datetime
from city_loader import build_or_load_city_list
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
UI_PATH = os.path.join(BASE_DIR, 'ui', 'sholat.ui')
RESOURCE_AUDIO = os.path.join(BASE_DIR, 'resources', 'adhan.mp3')

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        loader = QUiLoader()
        ui_file = QFile(UI_PATH)
        if not ui_file.exists():
            raise FileNotFoundError(f"UI file not found: {UI_PATH}")
        ui_file.open(QFile.ReadOnly)
        self.ui = loader.load(ui_file, None)
        ui_file.close()
        self.setCentralWidget(self.ui)
        self.setWindowTitle('Pengingat Waktu Sholat')

        # widgets
        self.labelClock = self.ui.findChild(QtWidgets.QLabel, 'labelClock')
        self.tableTimes = self.ui.findChild(QtWidgets.QTableWidget, 'tableTimes')
        self.btnChooseCity = self.ui.findChild(QtWidgets.QPushButton, 'btnChooseCity')
        self.btnRefresh = self.ui.findChild(QtWidgets.QPushButton, 'btnRefresh')
        self.btnPlayAdhan = self.ui.findChild(QtWidgets.QPushButton, 'btnPlayAdhan')
        self.btnSettings = self.ui.findChild(QtWidgets.QPushButton, 'btnSettings')

        # default
        self.city = 'Jakarta'
        self.country = 'Indonesia'
        self.method = 2
        self.prayer_timings = {}

        # media
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        if os.path.exists(RESOURCE_AUDIO):
            self.player.setSource(QtCore.QUrl.fromLocalFile(RESOURCE_AUDIO))

        # signals
        self.btnChooseCity.clicked.connect(self.choose_city)
        self.btnRefresh.clicked.connect(self.update_prayer_times)
        self.btnPlayAdhan.clicked.connect(self.play_adhan)
        self.btnSettings.clicked.connect(self.open_settings)

        # timers
        self.clock_timer = QtCore.QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)

        # check every minute for next prayer -> optional autoplay
        self.check_timer = QtCore.QTimer(self)
        self.check_timer.timeout.connect(self.check_next_prayer)
        self.check_timer.start(60 * 1000)

        # update prayer times every 30 minutes
        self.update_timer = QtCore.QTimer(self)
        self.update_timer.timeout.connect(self.update_prayer_times)
        self.update_timer.start(30 * 60 * 1000)

        # initial load
        self.update_prayer_times()

    def update_clock(self):
        now = datetime.now().strftime('%H:%M:%S')
        self.labelClock.setText(now)

    def update_prayer_times(self):
        timings = get_prayer_times_by_city(self.city, self.country)
        if timings:
            self.prayer_timings = timings
            self.populate_table(timings)
        else:
            QtWidgets.QMessageBox.warning(self, 'Error', 'Gagal mengambil jadwal sholat. Periksa koneksi internet atau ejaan kota.')

    def populate_table(self, timings: dict):
        order = [('Fajr','Subuh'), ('Dhuhr','Dzuhur'), ('Asr','Ashar'), ('Maghrib','Maghrib'), ('Isha','Isya')]
        self.tableTimes.clearContents()
        self.tableTimes.setRowCount(len(order))
        for row, (api_name, label) in enumerate(order):
            time_str = timings.get(api_name) or timings.get(api_name.capitalize()) or ''
            item_name = QtWidgets.QTableWidgetItem(label)
            item_time = QtWidgets.QTableWidgetItem(time_str)
            item_name.setFlags(item_name.flags() & ~QtCore.Qt.ItemIsEditable)
            item_time.setFlags(item_time.flags() & ~QtCore.Qt.ItemIsEditable)
            self.tableTimes.setItem(row, 0, item_name)
            self.tableTimes.setItem(row, 1, item_time)
        self.tableTimes.resizeColumnsToContents()

    def choose_city(self):
        cities = build_or_load_city_list()
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle('Pilih Kota / Kabupaten')
        layout = QtWidgets.QVBoxLayout(dlg)
        label = QtWidgets.QLabel('Ketik nama kota atau kabupaten, lalu pilih:')
        layout.addWidget(label)
        combo = QtWidgets.QComboBox()
        combo.setEditable(True)
        combo.setInsertPolicy(QtWidgets.QComboBox.NoInsert)
        combo.setFixedWidth(420)
        combo.addItems(cities)
        completer = combo.completer()
        completer.setCaseSensitivity(QtCore.Qt.CaseInsensitive)
        completer.setFilterMode(QtCore.Qt.MatchContains)
        idx = combo.findText(self.city, QtCore.Qt.MatchFixedString)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.setEditText(self.city)
        layout.addWidget(combo)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        layout.addWidget(buttons)
        if dlg.exec() == QtWidgets.QDialog.Accepted:
            chosen = combo.currentText().strip()
            if chosen:
                self.city = chosen
                self.update_prayer_times()

    def play_adhan(self):
        if not os.path.exists(RESOURCE_AUDIO):
            QtWidgets.QMessageBox.information(self, 'Info', 'File adhan.mp3 tidak ditemukan. Letakkan file adhan.mp3 di folder resources/')
            return
        self.player.stop()
        self.player.setPosition(0)
        self.player.play()

    def open_settings(self):
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle('Settings')
        layout = QtWidgets.QFormLayout(dlg)
        city_edit = QtWidgets.QLineEdit(self.city)
        country_edit = QtWidgets.QLineEdit(self.country)
        method_spin = QtWidgets.QSpinBox()
        method_spin.setRange(1, 12)
        method_spin.setValue(self.method)
        layout.addRow('City:', city_edit)
        layout.addRow('Country:', country_edit)
        layout.addRow('Method ID:', method_spin)
        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        layout.addRow(btns)
        if dlg.exec() == QtWidgets.QDialog.Accepted:
            self.city = city_edit.text().strip() or self.city
            self.country = country_edit.text().strip() or self.country
            self.method = method_spin.value()
            self.update_prayer_times()
            

    def check_next_prayer(self):
        # optional: highlight next prayer in table and autoplay adzan 1 minute before
        if not self.prayer_timings:
            return
        now = datetime.now()
        order = [('Fajr','Subuh', 'Fajr'), ('Dhuhr','Dzuhur', 'Dhuhr'), ('Asr','Ashar', 'Asr'), ('Maghrib','Maghrib', 'Maghrib'), ('Isha','Isya', 'Isha')]
        for row, (api_name, label, api_key) in enumerate(order):
            time_str = self.prayer_timings.get(api_key) or self.prayer_timings.get(api_name) or ''
            dt = hhmm_to_datetime(time_str)
            if not dt:
                continue
            # highlight next
            if dt > now:
                # select row
                self.tableTimes.selectRow(row)
                # autoplay 1 minute before (if file exists)
                diff = (dt - now).total_seconds()
                if 0 < diff <= 60 and os.path.exists(RESOURCE_AUDIO):
                    # play once
                    if self.player.playbackState() != QMediaPlayer.PlayingState:
                        self.play_adhan()
                break

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
