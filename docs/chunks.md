# Chunk-Manager ab v3.7.0

Nach einem Webupdate den optionalen Treiber einmalig als root aus dem entpackten, geprüften Release mit `bash install-chunks.sh` installieren. Das Skript installiert Debian-Bauwerkzeuge und erstellt eine separate Python-Umgebung unter `/opt/dracorock-chunks`. Es benötigt Internetzugriff auf Debian und PyPI. Bei funktionierendem Treiber aus dem Testbranch entfällt dieser Schritt.

Für eine vollständige Neuinstallation inklusive Treiber `DRACOROCK_CHUNKS=1 bash install.sh` verwenden. Der Treiber lässt sich mit `/opt/dracorock-chunks/bin/python tests/test_chunks.py` prüfen. Beide Tests müssen ohne Überspringen bestehen.

1. Minecraft über das Dashboard stoppen und bis zum Abschluss offline lassen.
2. Unter Welten die Quellwelt und Chunk-Manager öffnen. Dimension wählen.
3. X und Z sind Blockkoordinaten. Alle Zonen werden vereinigt. Außenmodus schützt
   jeden berührten Chunk. Innenmodus entfernt nur vollständig eingeschlossene Chunks.
   „Chunk“ wählt genau den Chunk der Koordinate, unabhängig von R.
4. Vorschau erstellen. Orange markiert zu entfernende Chunks. Bei weit auseinanderliegenden
   Chunks können sich Pixel überlagern. Koordinaten und Anzahl prüfen. Ein Klick ergänzt
   eine Zone und erfordert eine neue Vorschau.
5. Bestätigen erstellt ein Weltbackup, bearbeitet eine neue Kopie und prüft alle verbleibenden
   Schlüssel und Werte nach erneutem Öffnen. Keine automatische Umschaltung. Bei Abbruch
   Weltenliste und Backups prüfen, bevor der Vorgang wiederholt wird.
6. Kopie Chunks-… separat auswählen und starten. Ingame Inventare, Spawn, Add-ons, Portale,
   Dörfer und beide Seiten der Grenzen prüfen. Zum Zurückwechseln stoppen, Original wählen,
   starten. Außerhalb der Schutzzonen können Bauwerke fehlen und Spieler in Blöcken erscheinen.

Grenzen: 2 GiB, 30000 Dateien, 250000 versionierte Chunks je Dimension,
64 Zonen. Synchroner HTTP-Aufruf, bei großen Welten sind Zeitüberschreitungen möglich.
Erkannt werden Versionsschlüssel 44/118, bekannte Chunk-Tags und digp/actorprefix.
Globale Daten wie Dorf- und Portalinformationen sowie Add-on-Daten werden nicht
umgeschrieben. Die Datenprüfung belegt keine Ingame-Kompatibilität. Bei neuen Formaten
oder fehlenden Versionsschlüsseln können Daten unberücksichtigt bleiben.
