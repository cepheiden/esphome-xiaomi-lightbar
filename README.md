# Xiaomi Monitor Light Bar für ESPHome

Ein ESP32-S3 steuert die Xiaomi Mi Computer Monitor Light Bar mit dem runden 2,4-GHz-Drehregler direkt aus Home Assistant. Die vorhandene Fernbedienung bleibt gekoppelt. Ein zusätzliches Funkmodul ist nicht erforderlich.

**Experimentelle Version 0.1.0** · [Konfiguration für ESPHome](lightbar-github.yaml) · [Vorlage für die Zugangsdaten](secrets.example.yaml) · [English guide](README.en.md)

## Bedienung

| Home-Assistant-Taste | Wirkung | Im Test |
| --- | --- | --- |
| Brighter / Dimmer | Helligkeit relativ ändern | An der Lampe bestätigt |
| Cooler / Warmer | Farbtemperatur relativ ändern | Paketformat geprüft |
| Toggle | Ein/Aus umschalten | Paketformat geprüft |

Der Drehregler sendet nur in eine Richtung. Ein Taster vermeidet daher falsche Anzeigen für den Zustand der Leiste. Die Schrittweite lässt sich pro Richtung mit `steps` von 1 bis 4 festlegen. Ohne Angabe ist es ein Schritt.

**Nach jedem Tastendruck ist der S3 kurz offline.** WLAN und Lampensignal teilen sich den Funkteil. Der S3 beendet die API-Verbindung, sendet einen Befehl und startet neu. Im Test war die verschlüsselte API nach 3,1 bzw. 8,3 Sekunden wieder erreichbar. Home Assistant kann länger brauchen. Vor dem nächsten Befehl auf die Verfügbarkeit warten. Der Sender speichert keine ausstehenden Befehle und wiederholt beim Einschalten keinen Tastendruck.

## Was du brauchst

- Xiaomi Mi Computer Monitor Light Bar der ersten Generation mit 2,4-GHz-Drehregler (MJGJD01YL). Die 1S mit Bluetooth/WLAN ist nicht getestet.
- Ein dedizierter ESP32-S3 mit mindestens 4 MB Flash für das Beispiel mit OTA und ein USB-Datenkabel. Das Beispiel verwendet das Boardprofil `esp32-s3-devkitc-1`.
- ESPHome 2026.12.3 und ESP-IDF **5.5.5**. Die Versionsbindung ist beabsichtigt, da der Treiber interne Schnittstellen verwendet. Bluetooth, ESP-NOW und weitere Aufgaben, die durch einen Neustart gestört würden, gehören auf ein anderes Gerät.
- Ein 2,4-GHz-WLAN und die sechsstellige Hex-Kennung des eigenen Drehreglers.

## 1. Reglerkennung ermitteln

Wer die Kennung bereits kennt, kann direkt mit Schritt 2 beginnen. Den folgenden Schritt vor der Installation von ESPHome durchführen. Das Flashen kann die bestehende Firmware und Daten überschreiben. Ein freies Board verwenden oder vorher sichern.

1. Mit [ESP-SDR](https://espargos.net/espsdr/) die Burst-Firmware für ESP32-S3 mit Protokoll 6 und RX16 installieren. Dann die serielle Verbindung im Browser trennen.
2. Dieses Repository herunterladen und im Projektverzeichnis ausführen. Den Port anpassen, etwa `COM5` unter Windows oder `/dev/cu.usbmodem…` unter macOS.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r tools/requirements.txt
python -m serial.tools.list_ports
python tools/learn.py --port /dev/ttyUSB0
```

3. Nur den eigenen Regler nahe am Board hin und her drehen. Das Hilfsprogramm prüft die CRC und verlangt drei verschiedene Befehlszähler. Die ausgegebene Zeile `lightbar_remote_id` privat in `secrets.yaml` übernehmen. Anführungszeichen und führende Nullen beibehalten.

## 2. ESPHome installieren

1. [lightbar-github.yaml](lightbar-github.yaml) in den ESPHome Device Builder kopieren. Für einen lokalen Checkout stattdessen [lightbar.yaml](lightbar.yaml) neben dem Ordner `components` verwenden.
2. Die fünf Einträge aus [secrets.example.yaml](secrets.example.yaml) in der eigenen `secrets.yaml` ergänzen. Die API benötigt einen eigenen Schlüssel, z. B. aus `openssl rand -base64 32`. Für OTA ein separates Passwort mit `openssl rand -hex 24` erzeugen.
3. Konfiguration prüfen und beim ersten Mal per USB installieren. Die Beispielkonfiguration richtet zwei App-Partitionen für spätere OTA-Updates ein. Für bereits eingerichtete Geräte mit anderer Partitionstabelle erst das Speicherlayout abgleichen.

Alternativ im lokalen Checkout mit aktivierter Python-Umgebung ausführen.

```sh
python -m pip install esphome==2026.12.3
esphome config lightbar.yaml
esphome run lightbar.yaml --device /dev/ttyUSB0
```

## 3. In Home Assistant hinzufügen

Unter **Einstellungen → Geräte & Dienste** die entdeckte **Xiaomi Monitor Light Bar** hinzufügen und den Wert von `lightbar_api_key` eintragen. Bei manueller Einrichtung die [ESPHome-Integration](https://www.home-assistant.io/integrations/esphome/) mit `xiaomi-lightbar.local` oder der vom Router vergebenen Adresse und Port `6053` verwenden. Die [externe Komponente](https://esphome.io/components/external_components/) läuft auf dem ESP32. HACS ist dafür nicht nötig.

Zum Funktionstest die Leiste einschalten, Helligkeit auf Mitte stellen und den S3 zunächst in 10–30 cm Abstand platzieren. **Dimmer** drücken, die Wiederverbindung abwarten, dann **Brighter** drücken. Bei Empfangsproblemen die Reglerkennung prüfen. Eine Meldung über einen abgeschlossenen Funkbefehl bestätigt lediglich den Sendelauf auf dem ESP32.

## Technik und Grenzen

Der S3 erzeugt ein 2-Mbit/s-GFSK-Signal mit derselben Kennung, einem neuen 8-Bit-Zähler und einer CRC16. Ein Befehl wird auf 2406, 2415, 2443 und 2468 MHz zehnmal pro Kanal wiederholt. Die Frequenzkorrektur beruht auf einer Vergleichsmessung mit einem einzelnen Regler. Die tatsächliche Strahlungsleistung, die Nebenaussendungen und die maximale Reichweite wurden nicht gemessen. Die WLAN-Einstellung `output_power` ist keine Kalibrierung der Lampenaussendung. Nur mit eigenen Geräten und unter Beachtung der lokalen Funkvorschriften verwenden.

Die Beispielkonfiguration verwendet vollständige Funkkalibrierung beim Booten und 12 dB WLAN-Ausgangseinstellung. Im Test half diese Konfiguration bei abgebrochenen WLAN-Anmeldungen. Das Gerät startet bei jedem Befehl neu. Bei Automationen immer die erneute Verfügbarkeit abwarten und einen Umschaltbefehl nie blind wiederholen.

## Tests und Lizenz

`python -m unittest -v` prüft den Paketaufbau, die Signalerzeugung mit simuliertem Empfang, ungültige Pakete und die ESPHome-Konfiguration. Benötigt werden die oben genannten Python-Pakete und ein C-Compiler. Ohne installiertes ESPHome werden die Konfigurationstests übersprungen.

[GPL-3.0-or-later](LICENSE). Der S3-Treiber basiert auf [esp32-iq-tx](https://github.com/whstudio123/esp32-iq-tx). Grundlage des Paketformats ist die [Dokumentation von lamperez](https://github.com/lamperez/xiaomi-lightbar-nrf24). Weitere Angaben stehen in den [Quellenhinweisen](THIRD_PARTY_NOTICES.md). Unabhängiges Community-Projekt.
