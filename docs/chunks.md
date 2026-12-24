# Chunk-Manager

Auf Debian 13 mit x86-64 und dem System-Python 3.13 liefern Webupdate und Neuinstallation den LevelDB-Treiber automatisch mit. Ein bereits eingerichtetes Python-Umfeld bleibt erhalten. Der Welten-Manager prüft die SHA-256-Prüfsumme und lädt die native Bibliothek nur für den jeweiligen Auftrag als mcserver. Ein Rollback des Panels stellt auch die zugehörigen Treiberdateien wieder her.

Andere Architekturen oder Python-Versionen benötigen weiterhin einmalig `bash install-chunks.sh` als root im entpackten Release. Dafür werden Debian-Bauwerkzeuge und Internetzugang zu Debian und PyPI benötigt.

## Verwendung

1. Minecraft über das Dashboard stoppen und bis zum Abschluss offline lassen.
2. Unter Welten die Quellwelt und Chunk-Manager öffnen. Dimension wählen. Optional einen Namen für die neue Welt eingeben. Ohne Eingabe erhält die Kopie einen Namen wie `Chunks-…`.
3. X und Z sind Blockkoordinaten. Alle Zonen werden vereinigt. Außenmodus schützt
   jeden berührten Chunk. Innenmodus entfernt nur vollständig eingeschlossene Chunks.
   „Chunk“ wählt genau den Chunk der Koordinate, unabhängig von R.
4. Vorschau erstellen. Orange markiert zu entfernende Chunks. Bei weit auseinanderliegenden
   Chunks können sich Pixel überlagern. Koordinaten und Anzahl prüfen. Ein Klick ergänzt
   eine Zone und erfordert eine neue Vorschau.
5. Bestätigen erstellt ein Weltbackup, bearbeitet eine neue Kopie und prüft alle verbleibenden
   Schlüssel und Werte nach erneutem Öffnen. Keine automatische Umschaltung. Bei Abbruch
   Weltenliste und Backups prüfen, bevor der Vorgang wiederholt wird.
6. Die neue Kopie separat auswählen und starten. Ingame Inventare, Spawn, Add-ons, Portale,
   Dörfer und beide Seiten der Grenzen prüfen. Zum Zurückwechseln stoppen, Original wählen,
   starten. Außerhalb der Schutzzonen können Bauwerke fehlen und Spieler in Blöcken erscheinen.

Grenzen: 2 GiB, 30000 Dateien, 250000 versionierte Chunks je Dimension,
64 Zonen. Synchroner HTTP-Aufruf, bei großen Welten sind Zeitüberschreitungen möglich.
Erkannt werden Versionsschlüssel 44/118, bekannte Chunk-Tags und digp/actorprefix.
Globale Daten wie Dorf- und Portalinformationen sowie Add-on-Daten werden nicht
umgeschrieben. Die Datenprüfung belegt keine Ingame-Kompatibilität. Bei neuen Formaten
oder fehlenden Versionsschlüsseln können Daten unberücksichtigt bleiben.


## Treiberherkunft

Amulet-LevelDB 1.0.7, gebaut unter Debian 13 amd64 mit CPython 3.13 aus dem in install-chunks.sh festgelegten PyPI-Quellarchiv. Das Wheel enthält die Amulet Team License im Verzeichnis dist-info/licenses sowie den Urheberhinweis. Bei einem Treiberwechsel Wheel und Prüfsumme im Welten-Manager gemeinsam aktualisieren und die Tests unter Debian 13 wiederholen.

Required Notice: Copyright Amulet Team. (https://www.amuletmc.com/)
