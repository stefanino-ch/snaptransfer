"""
sacp_upload_gui.py

Created with the help of Claude AI.
Based on code of the sm2uploader project (sacp.go).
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
"""

import hashlib
import os
import socket
import struct
from typing import Callable, Optional

SACP_PORT = 8888
SACP_TIMEOUT = 5.0            # Seconds
SACP_DATA_LEN = 60 * 1024     # Block size (60 KiB)


# --------------------------------------------------------------------------
# Checksum
# --------------------------------------------------------------------------
def head_checksum(data: bytes) -> int:
    """
    CRC-8 (Polynom 7) for the first 6 Header-Bytes.
    """
    crc = 0
    poly = 7
    for byte in data:
        for j in range(8):
            bit = ((byte >> (7 - j)) & 1) == 1
            c07 = ((crc >> 7) & 1) == 1
            crc = (crc << 1) & 0xFF
            if bit != c07:
                crc ^= poly
    return crc & 0xFF


def u16_checksum(data: bytes, length: int) -> int:
    """
    16-Bit Checksum for the packets (One-complement).
    """
    check_num = 0
    if length > 0:
        for i in range(0, length - 1, 2):
            check_num += (data[i] << 8) | data[i + 1]
        if length % 2 != 0:
            check_num += data[length - 1]
    while check_num > 0xFFFF:
        check_num = (check_num >> 16) + (check_num & 0xFFFF)
    return (~check_num) & 0xFFFF


# --------------------------------------------------------------------------
# Packet creation / disassembly
# --------------------------------------------------------------------------
class SacpPacket:
    def __init__(self, receiver_id=0, sender_id=0, attribute=0, sequence=0,
                 command_set=0, command_id=0, data=b""):
        self.receiver_id = receiver_id
        self.sender_id = sender_id
        self.attribute = attribute
        self.sequence = sequence
        self.command_set = command_set
        self.command_id = command_id
        self.data = data

    def encode(self) -> bytes:
        result = bytearray(15 + len(self.data))
        result[0] = 0xAA
        result[1] = 0x55
        struct.pack_into("<H", result, 2, len(self.data) + 6 + 2)
        result[4] = 0x01                                   # SACP-Version
        result[5] = self.receiver_id
        result[6] = head_checksum(bytes(result[:6]))
        result[7] = self.sender_id
        result[8] = self.attribute
        struct.pack_into("<H", result, 9, self.sequence)
        result[11] = self.command_set
        result[12] = self.command_id
        result[13:13 + len(self.data)] = self.data
        chk = u16_checksum(bytes(result[7:]), len(self.data) + 6)
        struct.pack_into("<H", result, len(result) - 2, chk)
        return bytes(result)

    @staticmethod
    def decode(raw: bytes) -> "SacpPacket":
        if len(raw) < 13:
            raise ValueError(_("SACP-packet to short"))
        if raw[0] != 0xAA or raw[1] != 0x55:
            raise ValueError(_('Data does not look like SACP-package'))
        data_len = struct.unpack_from("<H", raw, 2)[0]
        if data_len != len(raw) - 7:
            raise ValueError(_('Wrong SACP-package length'))
        if raw[4] != 0x01:
            raise ValueError(_('Wrong SACP-version'))
        if head_checksum(raw[:6]) != raw[6]:
            raise ValueError(_('SACP header checksum wrong'))
        if struct.unpack_from("<H", raw, len(raw) - 2)[0] != \
                u16_checksum(raw[7:], data_len - 2):
            raise ValueError(_('SACP checksum wrong'))

        return SacpPacket(
            receiver_id=raw[5],
            sender_id=raw[7],
            attribute=raw[8],
            sequence=struct.unpack_from("<H", raw, 9)[0],
            command_set=raw[11],
            command_id=raw[12],
            data=raw[13:len(raw) - 2],
        )

def sacp_string(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<H", len(b)) + b

def sacp_bytes(b: bytes) -> bytes:
    return struct.pack("<H", len(b)) + b

# --------------------------------------------------------------------------
# Network
# --------------------------------------------------------------------------
def recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError(_('Printer has closed connection'))
        buf += chunk
    return bytes(buf)

def sacp_read(sock: socket.socket, timeout: float = SACP_TIMEOUT) -> SacpPacket:
    sock.settimeout(timeout)
    head = recv_exact(sock, 4)
    data_len = struct.unpack_from("<H", head, 2)[0]
    rest = recv_exact(sock, data_len + 3)
    return SacpPacket.decode(head + rest)

def sacp_connect(ip: str, timeout: float = SACP_TIMEOUT) -> socket.socket:
    sock = socket.create_connection((ip, SACP_PORT), timeout=timeout)
    try:
        hello = SacpPacket(
            receiver_id=2, sender_id=0, attribute=0, sequence=1,
            command_set=0x01, command_id=0x05,
            data=bytes([11, 0]) + b"sm2uploader" + bytes([0, 0, 0, 0]),
        )
        sock.settimeout(timeout)
        sock.sendall(hello.encode())

        while True:
            p = sacp_read(sock, timeout)
            if p.command_set == 0x01 and p.command_id == 0x05:
                break
    except Exception:
        sock.close()
        raise
    return sock

def sacp_disconnect(sock: socket.socket, timeout: float = SACP_TIMEOUT) -> None:
    sock.settimeout(timeout)
    sock.sendall(SacpPacket(
        receiver_id=2, sender_id=0, attribute=0, sequence=1,
        command_set=0x01, command_id=0x06, data=b"",
    ).encode())

# --------------------------------------------------------------------------
# Upload: Split the file into blocks and send them to the printer on request
# --------------------------------------------------------------------------
def sacp_start_upload(sock: socket.socket, filename: str, content: bytes,
                      timeout: float = SACP_TIMEOUT,
                      on_progress: Optional[Callable[[int, int], None]] = None) -> None:
    """
    on_progress(sent packages, packages total) will be called after every
    packet.
    """
    package_count = (len(content) // SACP_DATA_LEN) + 1
    md5_hex = hashlib.md5(content).hexdigest()

    # Start-packet: Filename, Total size, number of packets, MD5
    data = (
        sacp_string(filename)
        + struct.pack("<I", len(content))
        + struct.pack("<H", package_count)
        + sacp_string(md5_hex)
    )

    sock.settimeout(timeout)
    sock.sendall(SacpPacket(
        receiver_id=2, sender_id=0, attribute=0, sequence=1,
        command_set=0xB0, command_id=0x00, data=data,
    ).encode())

    while True:
        # First the reception, afterward the answer
        p = sacp_read(sock, 10.0)

        if p.command_set == 0xB0 and p.command_id == 0x00:
            pass  # will be ignored

        elif p.command_set == 0xB0 and p.command_id == 0x01:
            # Printer always requests a specific packet
            if len(p.data) < 4:
                raise ValueError(_('Block request to short'))
            md5_len = struct.unpack_from("<H", p.data, 0)[0]
            if len(p.data) < 2 + md5_len + 2:
                raise ValueError(_('Block request to short'))
            pkg_requested = struct.unpack_from("<H", p.data, 2 + md5_len)[0]

            if pkg_requested == package_count - 1:      # last package
                pkg_data = content[SACP_DATA_LEN * pkg_requested:]
            else:                                       # normal package
                pkg_data = content[SACP_DATA_LEN * pkg_requested:
                                   SACP_DATA_LEN * (pkg_requested + 1)]

            data = (
                bytes([0])
                + sacp_string(md5_hex)
                + struct.pack("<H", pkg_requested)
                + sacp_bytes(pkg_data)
            )

            sock.settimeout(timeout)
            sock.sendall(SacpPacket(
                receiver_id=2, sender_id=0, attribute=1,
                sequence=p.sequence, command_set=0xB0, command_id=0x01,
                data=data,
            ).encode())

            if on_progress is not None:
                on_progress(pkg_requested + 1, package_count)

        elif p.command_set == 0xB0 and p.command_id == 0x02:
            # Transfer completed
            if len(p.data) == 1 and p.data[0] == 0:
                sacp_disconnect(sock, timeout)
                return
            print(_('Unable to process b0/02 with invalid data'), p.data)

        # Ignore all other packets


# ==========================================================================
# GUI (PyQt6)
# ==========================================================================
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QProgressBar,
    QPushButton, QVBoxLayout, QDialog)


class UploadThread(QThread):
    """
    Runs the connection and upload in the background.
    """

    connected = pyqtSignal()
    progress = pyqtSignal(int, int)   # packets sent, packets total
    succeeded = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self, path: str, ip: str, parent=None):
        super().__init__(parent)
        self._path = path
        self._ip = ip
        self._sock: Optional[socket.socket] = None
        self._cancelled = False

    def cancel(self) -> None:
        """
        Terminates by closing the connection.
        """
        self._cancelled = True
        sock = self._sock
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass

    def run(self) -> None:
        try:
            with open(self._path, "rb") as f:
                content = f.read()
            filename = os.path.basename(self._path)

            self._sock = sacp_connect(self._ip)
            if self._cancelled:
                raise ConnectionError(_('terminated'))
            self.connected.emit()

            sacp_start_upload(self._sock, filename, content,
                              on_progress=self.progress.emit)
            self.succeeded.emit()
        except Exception as e:
            if self._cancelled:
                self.failed.emit(_('Transmission terminated'))
            else:
                self.failed.emit(str(e) or e.__class__.__name__)
        finally:
            if self._sock is not None:
                try:
                    self._sock.close()
                except OSError:
                    pass


class UploadWindow(QDialog):
    def __init__(self, path: str, ip: str, parent=None):
        super().__init__(parent )
        self.setWindowTitle(_('SACP-Upload'))
        self.setMinimumWidth(460)

        self.info_label = QLabel(_('File: %s\nPrinter: %s') %(os.path.basename(path), ip))
        self.status_label = QLabel(_('Connecting to %s:%s ...') %(ip, SACP_PORT))

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)       # undetermined, until the connection is established
        self.progress_bar.setTextVisible(True)

        self.button = QPushButton(_('Abort'))
        self.button.clicked.connect(self.on_button)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.info_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)
        layout.addLayout(buttons)

        self.finished_flag = False
        self.thread = UploadThread(path, ip, self)
        self.thread.connected.connect(self.on_connected)
        self.thread.progress.connect(self.on_progress)
        self.thread.succeeded.connect(self.on_succeeded)
        self.thread.failed.connect(self.on_failed)
        self.thread.start()

    def on_connected(self) -> None:
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.status_label.setText(_('Transferring ...'))

    def on_progress(self, sent: int, total: int) -> None:
        self.progress_bar.setValue(int(sent / total * 100))
        self.status_label.setText(f'Block {sent} / {total}')

    def on_succeeded(self) -> None:
        self.finished_flag = True
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.status_label.setText(_('Transfer done'))
        self.button.setText(_('Close'))

    def on_failed(self, message: str) -> None:
        self.finished_flag = True
        if self.progress_bar.maximum() == 0:     # still in indefinite mode
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
        self.status_label.setText(_('Error %s') %message)
        self.button.setText(_('Close'))

    def on_button(self) -> None:
        if self.finished_flag:
            self.close()
        else:
            self.status_label.setText(_('Aborting ...'))
            self.button.setEnabled(False)
            self.thread.cancel()

    def closeEvent(self, event) -> None:
        if self.thread.isRunning():
            self.thread.cancel()
            self.thread.wait()
        event.accept()
