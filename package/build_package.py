"""
Creates a single package including the whole application.

The package can easily be moved, installed and executed on
any computer, even if Python is not installed.
"""
import os
import sys
import shutil
import subprocess
from datetime import datetime

# Before the doc can be built, the root path of the project needs to be added
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, root_dir)

# Afterward the import
from doc.build_doc import build_doc

try:
    import _pyinstaller_hooks_contrib
except ImportError:
    print('Package "pyinstaller" not found. Please install it first.')
    sys.exit(1)


def build_package():
    """
    Takes care about the whole build process.

    * remove first the old package

    * rebuild of the documentation

    * create the new package, including a timestamp

    * create a .zip file

    * delete temporary folders and files
    """

    package_name = 'snaptransfer'

    print()

    curr_path = os.path.dirname(os.path.realpath(__file__))

    # Remove old package
    print('Remove old package...')
    path_name = os.path.join(curr_path, 'dist/')
    if os.path.isdir(path_name):
        shutil.rmtree(path_name)

    # rebuild the documentation
    build_doc(True)

    # Create package directory
    os.makedirs(path_name, exist_ok=True)

    # Create new package
    print('Execute pyinstaller...')

    os.chdir(curr_path)
    installer_exe = f'pyinstaller --noconfirm {package_name}.spec'
    subprocess.run(installer_exe, shell=1, check=0)

    print()

    # Create a simple text file with a name reflecting the current
    # date/ time. With the help of this file, the installed version
    # can easily be identified.
    # pylint: disable=C0209:consider-using-f-string
    # timestamp = '{:%Y-%m-%d-%H%M}'.format(datetime.now())
    timestamp = f'{datetime.now():%Y-%m-%d-%H%M}'

    print('Create timestamp file...')
    timestamp_path_name = os.path.join(curr_path,
                                       'dist',
                                       f'{package_name}',
                                       f'{timestamp}.txt')

    with open(timestamp_path_name, 'w', encoding='utf-8'):
        pass

    print('Create .zip file...')
    cmd = (f'python -m zipfile -c dist/{package_name}-{timestamp}'
           f'.zip dist/{package_name}/.')
    subprocess.run(cmd, shell=1, check=0)

    # Remove temporary created files and folders
    print()
    print('Cleanup...')
    # Remove whole build directory
    path_name = os.path.join(curr_path, 'build/')
    if os.path.isdir(path_name):
        shutil.rmtree(path_name)

    # Remove temporary files in dist directory
    path_name = os.path.join(curr_path, f'dist/{package_name}/')
    if os.path.isdir(path_name):
        shutil.rmtree(path_name)

    print('Done\n')
    path_name = os.path.join(curr_path, 'dist')
    print(f'The final .zip file can be found in {path_name}')
    print()


# Test sequence
if __name__ == "__main__":
    build_package()
