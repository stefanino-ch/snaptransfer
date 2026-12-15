"""
check_create_dir.py
"""
import os

def check_create_dir(path):
    """
    Cecks if a directory already exists. If not, creates it.

    :param path: Fully qualified path of the directory to check/ create.
    :return: na
    """
    if not os.path.exists(path):
        os.makedirs(path)
