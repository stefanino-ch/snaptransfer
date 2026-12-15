Konfiguration
*************

Die einzige Konfiguration welche vorgenommen werden muss, ist den Zieldrucker auszuwählen:

Dazu nach dem Starten die Taste *Konfigurieren* anklicken, es öffnet sich das Dialogfeld zum
Konfigurieren des Druckers.

Die Konfigurationsdatei im Hintergrund
======================================

Im Hintergrund wird das Verzeichnis welches zuletzt verwendet wurde, und der zuletzt konfigurierte Drucker
in eine Konfigurationsdatei geschrieben. Dies erlaubt das Wiederverwenden dieser Informationen bei der
nächsten Ausführung.

Die Konfigurationsdatei muss normalerweise nicht manuell verändert werden, sie wird vom Programm in
Hintergrund automatisch erstellt und jeweils aktualisiert.

Beispiel einer Konfigurationsdatei::

    [Application]
    data_root_dir = C:/Users/.../testfile                # Der zuletzt verwendete Ordner
    lang = de                                            # Von der Applikation erkannte Sprache.
                                                         # Aktuell unterstützte Sprachen de, en

    [Development]
    loglevel = INFO                                      # Definiert wie detailliert in die Log Datei
                                                         # geschrieben wird.

    [Printer]
    ip = 192.168.3.108                                   # IP Adresse des zuletzt konfigurierten Druckers
    id = Snapmaker                                       # Herstellername
    model = Snapmaker J1                                 # Modellname

In die Datei werden nur Informationen geschrieben, welche für die Ausfürung unmittelbar benötigt werden.

Eigene Konfigurationsdateien verwenden
--------------------------------------
Wer will kann eine eigene Konfigurationsdatei machen (nicht empfohlen) und beim Programmstart diese Datei zum
lesen bekanntgeben.

In diesem Falle sieht der Programmstart wie folgt aus::

    snaptransfer.exe --config_file  vollständiger-pfad-und-dateiname.ini
