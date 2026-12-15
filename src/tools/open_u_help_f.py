"""
open_u_help_f.py
"""

import os
import webbrowser

from tools.det_app_path_mode import det_app_path_mode

from tools.config import Config

def open_u_help_f(file_path_name):
    """
    Detects system language, and searches for the user help file in this
    language. If no appropriate file is found,  the main page is displayed.

    :param file_path_name: relative path within the userHelp directory
                           and name of the file to open
    :return: na
    """
    my_config = Config()

    # Check if there are user help files for the detected language
    lang_path = os.path.join(det_app_path_mode()[1],
                             my_config.props.get('Static', 'user_help_dir'),
                             my_config.props.get('Application', 'lang'))

    if os.path.isdir(lang_path):
        # There seems to be help files for the lang
        file = (os.path.realpath(os.path.join(lang_path,
                                              file_path_name)))
    else:
        # There are no helpfiles in the selected lang
        # Fallback to the same file in english
        file = (os.path.realpath(os.path.join(det_app_path_mode()[1],
                            my_config.props.get('Static', 'user_help_dir'),
                            'en',
                            file_path_name)))

    # Check if the file itself exists
    if os.path.isfile(file):
        # File exists, open it
        webbrowser.open('file://'+ file)
    else:
        # Open root help file
        webbrowser.open('file://'
                        + os.path.realpath(os.path.join(det_app_path_mode()[1],
                            my_config.props.get('Static', 'user_help_dir'),
                            'index.html')))
