# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Path setup --------------------------------------------------------------

# If extensions (or modules to document with autodoc) are in another directory,
# add these directories to sys.path here. If the directory is relative to the
# documentation root, use os.path.abspath to make it absolute, like shown here.
#
import os
import sys

# If Sphinx shall be run from command line or from vscode, two paths must be set. 
# https://stackoverflow.com/questions/64687973/how-to-correctly-set-up-a-project-directory-for-sphinx
rootdir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
print(rootdir)
sys.path.insert(0, rootdir)
srcdir= os.path.abspath(os.path.join(rootdir, 'src'))
print(srcdir)
sys.path.insert(0, srcdir)

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'snaptransfer'
copyright = '2026'
author = 'stefanino-ch'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = ['sphinx.ext.autodoc']

templates_path = ['_templates']
exclude_patterns = []

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'sphinxdoc'
html_static_path = ['_static']
