"""
HelpAbout.py
"""

import logging
import __init__

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QDialog
from PyQt6.QtWidgets import QGridLayout, QSizePolicy

from gui.WindowBtnBar import WindowBtnBar

class HelpAbout(QDialog):
    """
    Window displaying
        The help about information
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.helpAboutLicL = None
        self.helpAboutDevL = None
        self.helpAboutTextL = None
        self.font = None
        self.helpAboutTitleL = None
        self.__winGridRow = None
        self.windowGrid = None
        self.win = None
        self.btnBar = None

        self.build_window()

    def closeEvent(self, event):  # @UnusedVariable
        pass

    def build_window(self):
        """
        Builds the window.

        Structure:
            window
                windowGrid
                    helpAboutTitleL
                    helpAboutTextL
                    helpAboutDevL
                    helpAboutLicL

                    btn_bar
        """
        self.windowGrid = QGridLayout()
        self.__winGridRow = 0

        #############################
        # Add window specifics here
        self.setWindowTitle(_("About"))

        self.helpAboutTitleL = QLabel(_(getattr(__init__, '__appname__')))
        # set font
        self.font = QFont()
        self.font.setPointSize(20)
        self.font.setBold(True)
        self.helpAboutTitleL.setFont(self.font)

        self.windowGrid.addWidget(self.helpAboutTitleL,
                                  self.__winGridRow,
                                  0,
                                  Qt.AlignmentFlag.AlignLeft)
        self.__winGridRow += 1

        self.helpAboutTextL = QLabel(_('Current Version: \t%s')
                                     % getattr(__init__, '__version__'))
        self.windowGrid.addWidget(self.helpAboutTextL,
                                  self.__winGridRow, 0,
                                  Qt.AlignmentFlag.AlignLeft)
        self.__winGridRow += 1

        self.helpAboutDevL = QLabel(_('Developers: \t\t%s')
                                    % getattr(__init__, '__developers__'))
        self.windowGrid.addWidget(self.helpAboutDevL,
                                  self.__winGridRow, 0,
                                  Qt.AlignmentFlag.AlignLeft)
        self.__winGridRow += 1

        self.helpAboutLicL = QLabel(_('General Public License GNU GPL 3.0'))
        self.windowGrid.addWidget(self.helpAboutLicL,
                                  self.__winGridRow, 0,
                                  Qt.AlignmentFlag.AlignLeft)
        self.__winGridRow += 1

        #############################
        # Rest of standard window setups
        self.btnBar = WindowBtnBar(0b0100)
        self.btnBar.setSizePolicy(QSizePolicy(QSizePolicy.Policy.Fixed,
                                              QSizePolicy.Policy.Fixed))
        self.btnBar.my_signal.connect(self.btn_press)

        self.windowGrid.addWidget(self.btnBar,
                                  self.__winGridRow, 0,
                                  Qt.AlignmentFlag.AlignRight)
        self.__winGridRow += 1

        self.setLayout(self.windowGrid)

    def btn_press(self, q):
        if q == 'Ok':
            self.close()
        else:
            logging.error('unrecognized button press ' + q)
