"""
sacp_discover_gui.py

Created with the help of Claude AI.
Based on code of the sm2uploader project (discover.go / printer.go).
https://github.com/macdylan/sm2uploader

The sm2uploader project is developed under the MIT License:

MIT License
Copyright (c) 2023 Anton Skorochod
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

-------------------------------------------------------------------------------

Searches Snapmaker 3D printers within the network.
Found printers will be displayed in a list, allowing the user to select the
printer to which the data files shall be transferred. .
"""

import socket
import threading
import time
from dataclasses import dataclass
from typing import Callable, List, Optional

from tools.config import Config

DISCOVER_PORT = 20054
DISCOVER_MESSAGE = b"discover"
DEFAULT_TIMEOUT = 4.0               # seconds


@dataclass
class Printer:
    """
    Represents one single printer.
    Based on printer.go
    """
    ip: str
    id: str
    model: str
    token: str = ""
    sacp: bool = False

    def __str__(self) -> str:
        return f"{self.id}@{self.ip} - {self.model}"


def parse_printer(resp: bytes) -> Optional[Printer]:
    """
    Evaluates a printer's response, for example:
    Snapmaker J1X123P@192.168.1.201|model:Snapmaker J1|status:IDLE|SACP:1
    Returns “None” if the response is invalid.
    """
    msg = resp.decode("utf-8", errors="replace")
    if "|model:" not in msg or "@" not in msg:
        return None

    parts = msg.split("|")
    at = parts[0].rfind("@")
    printer_id = parts[0][:at]
    ip = parts[0][at + 1:]
    model = parts[1][parts[1].find(":") + 1:]
    sacp = "SACP:1" in msg

    return Printer(ip=ip, id=printer_id, model=model, token="", sacp=sacp)

# Broadcast address (out of getBroadcastAddresses)
def _ip_to_int(ip: str) -> int:
    return int.from_bytes(socket.inet_aton(ip), "big")

def _int_to_ip(n: int) -> str:
    return socket.inet_ntoa(n.to_bytes(4, "big"))


def _default_mask(ip: str) -> Optional[int]:
    """
    Class based standard netmask. Similar to net.IP.DefaultMask in Go.
    """
    first = int(ip.split(".")[0])
    if first < 128:
        return 0xFF000000      # Class A
    if first < 192:
        return 0xFFFF0000      # Class B
    if first < 224:
        return 0xFFFFFF00      # Class C
    return None                # Multicast/ reserved: non-standard mask


def _local_ipv4_addresses() -> List[str]:
    """
    All local IPv4 addresses, without Loopback
    """
    found = []

    # 1) Privileged: psutil (complete list of all interfaces)
    try:
        import psutil
        for addrs in psutil.net_if_addrs().values():
            for a in addrs:
                if a.family == socket.AF_INET:
                    found.append(a.address)
    except ImportError:
        psutil = None
        # 2) replacement with standard libs
        try:
            for info in socket.getaddrinfo(socket.gethostname(), None,
                                           socket.AF_INET):
                found.append(info[4][0])
        except OSError:
            pass
        # Address of the interface for the std route (nothing will be sent)
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("10.255.255.255", 1))
                found.append(s.getsockname()[0])
        except OSError:
            pass

    return [ip for ip in found if not ip.startswith("127.")]

def get_broadcast_addresses() -> List[str]:
    addr_set = []
    for ip in _local_ipv4_addresses():
        mask = _default_mask(ip)
        if mask is None:
            continue
        # Set all Host Bits to 1: Address OR inverted Mask
        baddr = _int_to_ip(_ip_to_int(ip) | (~mask & 0xFFFFFFFF))
        if baddr not in addr_set:
            addr_set.append(baddr)
    return addr_set


# --------------------------------------------------------------------------
# Discover (aus discover.go)
# --------------------------------------------------------------------------
def discover(timeout: float = DEFAULT_TIMEOUT, debug: bool = False,
             on_found: Optional[Callable[[Printer], None]] = None) -> List[Printer]:
    """
    Searches printers via UDP-broadcast.

    on_found will be called as a background tread for each individual printer
    at the moment the response arrives. This allows the live update of the GUI.

    :return: List of found printers
    """
    printers: List[Printer] = []
    lock = threading.Lock()

    def discover_printer(addr: str) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.bind(("", 0))
            deadline = time.monotonic() + timeout

            if debug:
                print(_('-- Discovering on %s:%s') %(addr, DISCOVER_PORT))

            sock.sendto(DISCOVER_MESSAGE, (addr, DISCOVER_PORT))

            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                sock.settimeout(remaining)
                try:
                    data, _ = sock.recvfrom(1500)
                except socket.timeout:
                    break

                if debug:
                    print(_('-- Discover got %s bytes %s' %(len(data), data)))

                printer = parse_printer(data)
                if printer is None:
                    continue
                with lock:
                    printers.append(printer)
                if on_found is not None:
                    on_found(printer)
        except OSError as e:
            print(_('Error discovering on %s: %s' %(addr, e)))
        finally:
            sock.close()

    threads = [threading.Thread(target=discover_printer, args=(a,))
               for a in get_broadcast_addresses()]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    return printers

def ping(ip: str, port: int, timeout: float = 2.0) -> bool:
    """
    Checks if a printer can be reached via ping.
    Out of connector.go

    :param ip: IP address of the printer
    :param port: Port number of the printer
    :param timeout: Check timeout
    :return: True if printer responds, False otherwise
    """
    if timeout <= 0:
        timeout = 2.0
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


# ==========================================================================
# GUI (PyQt6)
# ==========================================================================
from PyQt6.QtCore import QAbstractListModel, QModelIndex, Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox, QHBoxLayout, QLabel, QListView,
    QPushButton, QVBoxLayout, QDialog,
)


class PrinterListModel(QAbstractListModel):
    """
    Data model for the ListView showing the found printers.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._printers: List[Printer] = []

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._printers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._printers)):
            return None
        p = self._printers[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{p.id}@{p.ip} - {p.model}"
        if role == Qt.ItemDataRole.UserRole:
            return p
        return None

    def printer_at(self, row: int) -> Optional[Printer]:
        if 0 <= row < len(self._printers):
            return self._printers[row]
        return None

    def add_printer(self, printer: Printer) -> None:
        # Show double answers only once (same IPs will be skipped)
        if any(p.ip == printer.ip for p in self._printers):
            return
        row = len(self._printers)
        self.beginInsertRows(QModelIndex(), row, row)
        self._printers.append(printer)
        self.endInsertRows()

    def clear(self) -> None:
        self.beginResetModel()
        self._printers.clear()
        self.endResetModel()


class DiscoverThread(QThread):
    """
    Executes the blocking search in the background.
    """
    printer_found = pyqtSignal(object)

    def __init__(self, timeout: float, parent=None):
        super().__init__(parent)
        self._timeout = timeout

    def run(self) -> None:
        discover(self._timeout, on_found=self.printer_found.emit)


class SetupPrinterWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = Config()

        self.setWindowTitle(_('Search Snapmaker 3D printers'))
        self.resize(560, 380)

        self.thread: Optional[DiscoverThread] = None

        # GUI elements
        self.timeout_box = QDoubleSpinBox()
        self.timeout_box.setRange(1.0, 30.0)
        self.timeout_box.setValue(DEFAULT_TIMEOUT)
        self.timeout_box.setSuffix(" s")

        self.search_button = QPushButton(_('Search'))
        self.search_button.clicked.connect(self.start_search)

        self.model = PrinterListModel(self)
        self.list_view = QListView()
        self.list_view.setModel(self.model)
        self.list_view.setEditTriggers(QListView.EditTrigger.NoEditTriggers)
        self.list_view.selectionModel().currentChanged.connect(self.show_details)

        self.detail_label = QLabel("")
        self.detail_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        self.status_label = QLabel(_('Ready'))

        # Layout
        top = QHBoxLayout()
        top.addWidget(QLabel("Timeout:"))
        top.addWidget(self.timeout_box)
        top.addStretch()
        top.addWidget(self.search_button)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.list_view)
        layout.addWidget(self.detail_label)
        layout.addWidget(self.status_label)

        self.initial_details_setup()

    def start_search(self) -> None:
        if self.thread is not None and self.thread.isRunning():
            return
        self.model.clear()
        self.detail_label.setText("")
        self.search_button.setEnabled(False)
        self.timeout_box.setEnabled(False)
        self.status_label.setText(_('Searching ...'))

        self.thread = DiscoverThread(self.timeout_box.value(), self)
        self.thread.printer_found.connect(self.model.add_printer)
        self.thread.finished.connect(self.search_finished)
        self.thread.start()

    def search_finished(self) -> None:
        self.search_button.setEnabled(True)
        self.timeout_box.setEnabled(True)
        n = self.model.rowCount()
        if n > 0:
            self.status_label.setText(_('%s Printer found' %n))
        else:
            self.status_label.setText(_('No Printer found'))

    def show_details(self, current: QModelIndex, _previous: QModelIndex) -> None:
        p = self.model.printer_at(current.row()) if current.isValid() else None
        if p is None:
            self.detail_label.setText("")
            return
        y_n = _('yes') if p.sacp else _('no')
        self.detail_label.setText(
            f"IP: {p.ip}   ID: {p.id}   Printer: {p.model}   "
            f"SACP: {y_n}")

        self.remember_setup(p.ip, p.id, p.model)

    def closeEvent(self, event) -> None:
        # Wait for the end of the running search, to assure the threads
        # are terminated properly.
        if self.thread is not None and self.thread.isRunning():
            self.thread.wait()
        event.accept()

    def remember_setup(self, ip, id, model) -> None:
        if not self.config.props.has_section('Printer'):
            self.config.props.add_section('Printer')

        self.config.props.set('Printer', 'ip', ip)
        self.config.props.set('Printer', 'id', id)
        self.config.props.set('Printer', 'model', model)

    def initial_details_setup(self) -> None:
        if self.config.props.has_section('Printer'):
            ip = self.config.props.get('Printer', 'ip')
            id = self.config.props.get('Printer', 'id')
            model = self.config.props.get('Printer', 'model')
            self.detail_label.setText(f"IP: {ip}   ID: {id}   Printer: {model}")
