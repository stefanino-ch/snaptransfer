"""
MainWindow.py
"""
import argparse
import gettext
import logging.config
import os
import sys

from PyQt6.QtCore import QDir
from PyQt6.QtGui import QAction, QFileSystemModel
from PyQt6.QtWidgets import (QMainWindow, \
    QLabel, QStatusBar, QWidget, QVBoxLayout, QTreeView, \
    QPushButton, QHBoxLayout)

import __init__
from gui.HelpAbout import HelpAbout
from tools.check_create_dir import check_create_dir
from tools.config import Config, derive_data_root_dir
from tools.det_app_path_mode import det_app_path_mode
from tools.open_u_help_f import open_u_help_f

from tools.sacp_discover_gui import SetupPrinterWindow
from tools.sacp_upload_gui import UploadWindow


def init_argparse(app_path,
                  def_config_file_name='snaptransfer.ini') \
        -> argparse.ArgumentParser:
    """
    Initialization of the command line parser.

    :param app_path: Full path and filename to the application
    :param def_config_file_name: default name of the config file to be opened
        in case no filename has been specified as cmd line argument.

    :return: Initialized parser
    """
    def_conf_p_n = os.path.join(app_path, def_config_file_name)

    parser = argparse.ArgumentParser()
    parser.add_argument("--config_file",
                        nargs=1,
                        default=[def_conf_p_n],
                        help="Full path and filename to the " +
                        "config file to be used. If not set " +
                        f"{def_conf_p_n} will be used.")
    return parser

def setup_logging(data_root, loglevel):
    """
    Configuration of the logging functionality.
    """
    # Make sure logging directory exists
    check_create_dir(data_root)

    logger = logging.getLogger()

    # Remove all already existing stream handlers
    for h in logger.handlers[:]:
        logger.removeHandler(h)
        h.close()

    p_f_name = str(os.path.join(data_root,
                            getattr(__init__, '__appname__') + '.log'))
    file_handler = logging.FileHandler(p_f_name,
                                       mode="w", encoding="utf-8")
    logger.addHandler(file_handler)
    formatter = logging.Formatter(
        "{asctime} {module:>15}.{funcName:<15}:{lineno}\t"
        "{levelname:>10} {message}",
        style="{",
        datefmt="%Y-%m-%d %H:%M")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.setLevel(loglevel)


class MainWindow(QMainWindow):
    """
    :class: Creates the main window of the application
    """

    config = None
    help_about_w = None

    def __init__(self, parent=None):
        """
        Class initialization
        """
        self.upload_window = None
        self.run_mode, self.app_path = det_app_path_mode()
        self.setup_window = None

        # Handle command line argument
        my_argparser = init_argparse(derive_data_root_dir())
        my_args = my_argparser.parse_args()

        # Create logger
        setup_logging(derive_data_root_dir(), logging.DEBUG)

        # Read config file
        self.config = Config(my_args.config_file[0])

        logging.getLogger().setLevel(self.config.props.get('Development',
                              'loglevel'))

        logging.info("Application started")

        # Setup translation
        locale_path = os.path.join(self.app_path, 'translations')
        try:
            translation_lang = gettext.translation('snaptransfer',
                locale_path,
                languages=[self.config.props.get('Application', 'lang')])
            translation_lang.install()
        except FileNotFoundError:
            logging.exception('Translation files not found.')
            logging.info('Using default language.')
            domain_n = getattr(__init__, '__appname__')
            translation_lang = gettext.translation(domain_n,
                                                   locale_path,
                                                   languages=['en'])
            translation_lang.install()

        # Start with the GUI
        super(MainWindow, self).__init__(parent)

        self.setWindowTitle("%s %s" % (getattr(__init__, '__appname__'),
                                       getattr(__init__, '__version__')))
        self.mainMenu = self.menuBar()

        # Build the individual menus
        self.build_file_menu()
        self.build_help_menu()

        # Setup main layout
        self.main_layout = QHBoxLayout()

        # Create the directory tree view
        # -------------------------------
        self.dir_model = QFileSystemModel()
        self.dir_model.setFilter(QDir.Filter.AllDirs
                                 | QDir.Filter.Files
                                 | QDir.Filter.NoDotAndDotDot)
        self.dir_model.setNameFilters(['*.gcode'])
        self.dir_model.setNameFilterDisables(False)
        self.dir_model.setRootPath('')
        # Create the view
        self.dir_tree = QTreeView()
        self.dir_tree.setModel(self.dir_model)
        self.dir_tree.setColumnWidth(0, 350)
        self.dir_tree.hideColumn(2)  # type
        self.dir_tree.setColumnWidth(3, 50)
        # Add the widget to the layout
        self.main_layout.addWidget(self.dir_tree)
        self.dir_tree.setMinimumSize(600, 500)
        w = QWidget()
        w.setLayout(self.main_layout)
        self.setCentralWidget(w)

        # setup buttons
        self.transfer_b = QPushButton(_('Transfer'))
        self.transfer_b.setMinimumSize(0, 100)
        self.transfer_b.clicked.connect(self.transfer_b_clicked)
        self.setup_b = QPushButton(_('Setup'))
        self.setup_b.clicked.connect(self.setup_b_clicked)
        self.button_layout = QVBoxLayout()
        self.button_layout.addWidget(self.transfer_b)
        self.button_layout.addWidget(self.setup_b)
        self.button_layout.addStretch()
        self.main_layout.addLayout(self.button_layout)

        # Create the status bar
        self.statusBar = QStatusBar()
        self.statusBar_l = QLabel()
        self.statusBar.addPermanentWidget(self.statusBar_l)
        self.statusBar_l.setText(_('Data directory: %s')
                                 % (derive_data_root_dir()))
        self.setStatusBar(self.statusBar)

        dir_path = self.config.props.get('Application', 'data_root_dir')
        dir_index = self.dir_model.index(dir_path)
        self.dir_tree.setCurrentIndex(dir_index)
        self.dir_tree.expand(dir_index)
        # Setup connections
        self.dir_tree.selectionModel().currentChanged.connect(
            self._on_current_changed)

    def build_file_menu(self):
        """
        Build the complete file menu
        """
        # Define the actions
        file_exit_act = QAction(_('Exit'), self)
        file_exit_act.setStatusTip(_('Leave the app'))
        file_exit_act.triggered.connect(self.file_exit)

        # Build the menu
        file_menu = self.mainMenu.addMenu(_('File'))

        file_menu.addSeparator()
        file_menu.addAction(file_exit_act)

    def closeEvent(self, event):
        event.ignore()
        self.file_exit()

    def file_exit(self):
        """
        Does all the work to close properly the application.

        :return: na
        """
        self.config.save_config_file()
        sys.exit()

    def build_help_menu(self):
        """
        Builds the help menu

        :return: na
        """
        online_help_act = QAction(_('Online Help'), self)
        online_help_act.setStatusTip(_('Opens the online help in your browser'))
        online_help_act.triggered.connect(self.online_help)

        help_about_act = QAction(_('About'), self)
        help_about_act.setStatusTip(_('Short info about the program'))
        help_about_act.triggered.connect(self.help_about)

        # Build the menu
        file_menu = self.mainMenu.addMenu(_('Help'))
        file_menu.addAction(online_help_act)
        file_menu.addAction(help_about_act)

    @staticmethod
    def online_help():
        """
        Opens the online help in the browser
        """
        open_u_help_f('index.html')

    def help_about(self):
        """
        Opens the Help About window.
        """
        self.help_about_w = HelpAbout(self)
        self.help_about_w.exec()

    def _on_current_changed(self, current, previous):
        """
        Will be called if a new directory or file will be selected by the user.

        :param current: index of the current selection
        :param previous: index of the previous selection
        :return: na
        """
        path = self.dir_model.filePath(current)
        logging.debug(f'New selection: {path}')

        if os.path.isfile(path):
            # user has selected a file, remember the directory
            path = os.path.dirname(path)

        self.config.props.set('Application',
                        'data_root_dir',
                              path)

    def transfer_b_clicked(self):
        """
        Will be called when the user clicks the transfer button.

        :return: na
        """
        logging.debug('transfer_b_clicked')
        path = None
        ip = None

        index = self.dir_tree.currentIndex()
        if index.isValid():
            path = self.dir_model.filePath(index)
            if os.path.isfile(path):
                logging.debug(f'Upload file {path}')
            else:
                self.statusBar.showMessage(_('No file selected'), 3000)
                logging.debug(f'No file selected')
                path = None
        else:
            logging.debug(f'No file selected')

        if self.config.props.has_section('Printer'):
            ip = self.config.props.get('Printer', 'ip')

        if path is not None and ip is not None:
            logging.debug(f'Transfer from {path} to {ip}')
            self.upload_window = UploadWindow(path, ip)
            self.upload_window.show()

    def setup_b_clicked(self):
        """
        Will be called, if the user clicks the setup button.

        :return: na
        """
        logging.debug('setup_b_clicked')

        if self.setup_window is None:
            self.setup_window = SetupPrinterWindow(self)
            self.setup_window.show()
        else:
            self.setup_window.close()
            self.setup_window = None
