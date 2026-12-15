"""
config.py
"""

import configparser
import locale
import logging
import os
import pathlib
import platform

from PyQt6.QtCore import QObject

import __init__
from tools.check_create_dir import check_create_dir
from tools.det_app_path_mode import det_app_path_mode


class Singleton(type(QObject), type):
    """
    :class: Parent class used to build the individual singletons across
            the application.
    """
    def __init__(cls, name, bases, p_dict):  # @NoSelf @ReservedAssignment
        super().__init__(name, bases, p_dict)
        cls._instance = None

    def __call__(cls, *args, **kwargs):  # @NoSelf
        if cls._instance is None:
            cls._instance = super().__call__(*args, **kwargs)
        return cls._instance

def derive_data_root_dir() -> pathlib.Path:
    """
    https://stackoverflow.com/questions/19078969/python-getting-appdata-folder-in-a-cross-platform-way

    Returns a parent directory path
    where persistent application db can be stored.

    # linux: ~/.local/share
    # macOS: ~/Library/Application Support
    # windows: C:/Users/<USER>/AppData/Roaming
    """
    home = pathlib.Path.home()
    data_root_dir = None

    match platform.uname()[0]:
        case 'Windows':
            data_root_dir = os.path.join(home,
                                'AppData',
                                'Roaming',
                                getattr(__init__, '__appname__'))
        case 'Linux':
            data_root_dir = os.path.join(home,
                                '.local'
                                'share',
                                getattr(__init__, '__appname__'))
        case _:
            logging.error('Unknown system, unable to determine '
                            'db root directory.'
                          'Using application dir instead.')
            data_root_dir = det_app_path_mode()[0]

    return data_root_dir

def get_user_home_dir():
    """
    Returns the user home directory.

    :return: user home directory
    """
    return pathlib.Path.home()


class Config(QObject, metaclass=Singleton):
    """
    Does all the necessary work to read and save global program configurations.

    Implements Singleton: even if the class is instantiated multiple times
    during execution, always the same data will be used.

    At first instantiation the data is read from the config file.
    If there is no config file, default data will be used during execution.

    Provides as well a method to save the data back to the config file.
    """
    props = None
    p_n_config_file = None

    def __init__(self, p_n_config_file=None):
        """
        Class initialization
        """
        super().__init__()

        # Remember the config file path and name
        self.p_n_config_file = p_n_config_file

        # Parse configuration
        self.props = configparser.ConfigParser()

        if not os.path.isfile(p_n_config_file):
            logging.error(f'Can not read config file {p_n_config_file}.')
            print(f'Can not read config file {p_n_config_file}.')

            # self.app_path = det_app_path_mode()[1]
            self.data_root = derive_data_root_dir()
            logging.info('Default config file will be created in '
                         f'{self.data_root} ')
            print('Default config file will be created in '
                         f'{self.data_root} ')

            # Create an empty file
            f_name = getattr(__init__, '__appname__') + '.ini'
            p_n_config_file = os.path.join(self.data_root, f_name)

            # Make sure data_root exists
            check_create_dir(self.data_root)

            config_file = open(p_n_config_file, 'w')
            config_file.close()

        # Read the file
        self.props.read(p_n_config_file)

        # Check for empty values upon first startup
        self.check_for_missing_values(p_n_config_file)
        self.check_lang()
        self.add_static_values()

    def check_for_missing_values(self, config_file_p_n):
        """
        Checks if the loaded config has missing values.
        If missing values are found, they will be added.

        :param config_file_p_n: Fully qualified path and name of config file.
        :return: na
        """
        # Section Application
        if not self.props.has_section('Application'):
            self.props.add_section('Application')

        # Values within Application section
        if not self.props.has_option('Application',
                                      'data_root_dir'):
            self.props.set('Application',
                            'data_root_dir',
                            '')

        if not self.props.has_option('Application',
                                      'lang'):
            self.props.set('Application',
                            'lang',
                            '')

        # Section Development
        if not self.props.has_section('Development'):
            self.props.add_section('Development')

        if not self.props.has_option('Development',
                                      'loglevel'):
            self.props.set('Development',
                            'loglevel',
                            'INFO')

        # Write defaults and missing values to config file
        with open(config_file_p_n, 'w') as configfile:
            self.props.write(configfile)

    def check_lang(self):
        """
        Checks if the loaded config has the lang property set.
        If yes: nothing will happen.
        If no: temporarily for the session, the user lang derived from the
               system will be used.

        :return: na
        """
        if self.props.get('Application', 'lang') == '':
            # There is no user defined setting in the config file
            # Set the value temporary for the session
            my_language = 'en'
            my_locale = locale.getdefaultlocale()
            logging.debug(f'System locale: {my_locale}')

            match platform.uname()[0]:
                case 'Linux':
                    my_language = (my_locale[0].split('-'))[0]
                case 'Windows':
                    my_language = (my_locale[0].split('_'))[0]
                case _:
                    logging.warning('Unknown system, unable to determine '
                                    'language automatically.')

            logging.debug(f'Platform: {platform.uname()}')
            logging.info(f'Language set |{my_language}|')
            self.props.set('Application', 'lang', my_language)
        else:
            logging.info('Language set by config file: '
                         f'{self.props.get('Application', 'lang')}')


    def add_static_values(self):
        """
        Adds static values to the config only needed during execution.

        :return: na
        """
        self.props.add_section('Static')

        self.props.set('Static',
                        'user_help_dir',
                        'user_help')

        self.props.set('Static',
                        'lcl_log_dir',
                        'log')

    def save_config_file(self):
        """
        Saves the current settings to the config file.

        :return: na
        """

        # remove all static values
        logging.debug('Removing static values from config')
        self.props.remove_section("Static")

        # write the rest of the settings to the config file
        logging.debug(f'Saving config file: {self.p_n_config_file}')
        with open(self.p_n_config_file, 'w') as configfile:
            self.props.write(configfile)
