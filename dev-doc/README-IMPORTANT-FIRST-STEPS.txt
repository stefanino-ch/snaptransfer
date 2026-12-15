How to build initially the development environment
==================================================

Console/ Power Shell
--------------------

Create the directory which will contain all the development 
stuff.
> mkdir snaptransfer

Change into this directory and sync the source tree.
> cd snaptransfer
> git clone git@github.com:stefanino-ch/snaptransfer.git

If you never have used before virtualenv on your computer, 
you must install it before use.
> pip install virtualenv

Change into the source root directory and create the 
virtual environment.
> cd snaptransfer
> virtualenv .venv

Activate the virtual environment
> .\.venv\Scripts\activate.ps1
.ps1 is the extension used by PowerShell.
If you use the old dos shell, run the .bat script.

Upgrade pip
(.venv)> python.exe -m pip install --upgrade pip

Install the libraries needed
(.venv)> pip install sphinx
(.venv)> pip install pyinstaller
(.venv)> pip install PyQt6
