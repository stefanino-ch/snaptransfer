Configuration
*************

The only configuration required is to select the target printer:

To do this, click the *Configure* button after starting the programme; this will open the dialogue box for
configuring the printer.

The configuration file in the background
======================================

In the background, the directory that was last used and the printer that was last configured
are written to a configuration file. This allows this information to be reused the
next time the programme is run.

The configuration file does not normally need to be edited manually; it is
automatically created and updated by the programme in the background.

Example of a configuration::

    [Application]
    data_root_dir = C:/Users/.../testfile                # Last used folder
    lang = de                                            # Detected language
                                                         # Currently supported languages are de, en

    [Development]
    loglevel = INFO                                      # Controlls the information written to the logfile

    [Printer]
    ip = 192.168.3.108                                   # IP address of the last configured printer
    id = Snapmaker                                       # Brand name
    model = Snapmaker J1                                 # Model name

Only information that is directly required for the programme to run is written to the file.

Using your own configuration files
--------------------------------------
If you wish, you can create your own configuration file (not recommended) and specify this file for
reading when the programme starts.

In this case, the programme launch looks as follows::

    snaptransfer.exe --config_file  vollständiger-pfad-und-dateiname.ini
