"""
build_dok.py can be called directly from the command line.

There are two possibilities:
 * ``build_dok.py`` without an argument. Spinx will be started,
   all changed files will be updated.
 * ``build_dok.py force`` before the Spinx start, all generated
   files will be deleted. This might be helpful, if doc files are deleted
   or upon name changes.
"""

import os
import shutil
import sys
import subprocess

try:
    import sphinx
    print(sphinx)
except ImportError:
    print('To generate the documentation, the package "sphinx" must '
          'be installed first.')
    sphinx = None
    exit(1)


def build_doc(del_old_files=False):
    """
    A small helper script assisting in the generation
    of the developer dok.

     :param bool del_old_files: True will delete old files to force rebuild.
    """
    print()
    print('******************')
    print('Building User Doc ')
    print('******************')
    print()

    dirpath = os.path.dirname(os.path.realpath(__file__))

    build_path = os.path.join(dirpath, 'build')
    doctree_path = os.path.join(dirpath, 'build/doctree')
    html_path = os.path.join(dirpath, 'build/html')
    dirpath = os.path.dirname(os.path.realpath(__file__))
    static_path = os.path.join(dirpath, 'source/_static')

    if del_old_files:
        print('Deleting old files to force rebuild.')
        if os.path.isdir(doctree_path):
            shutil.rmtree(doctree_path)

        if os.path.isdir(html_path):
            shutil.rmtree(html_path)

    # Check if _static dir ist there
    if not os.path.isdir(static_path):
        os.mkdir(static_path)

    # Check if _build dir ist there
    if not os.path.isdir(build_path):
        os.mkdir(build_path)

    print()
    print('...starting Sphinx...')
    doctree_path = os.path.join(dirpath, 'make.bat html')
    subprocess.run(doctree_path)

    print()
    print('...removing old help files in source tree...')
    tgt_path = os.path.join(dirpath, '../src/user_help')
    if os.path.isdir(tgt_path):
        shutil.rmtree(tgt_path)

    print()
    print('...copying new files in source tree...')
    shutil.copytree(html_path, tgt_path, ignore=None)

    print('...done')


if __name__ == "__main__":
    if len(sys.argv) >= 2:
        if sys.argv[1] == 'force':
            build_doc(del_old_files=True)
    else:
        build_doc(del_old_files=False)
