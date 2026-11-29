# FlowStation Home Assistant Integration

Lokale, unveröffentlichte Custom-Integration für eine FlowStation am Raspberry Pi. Die Installation auf HASS erfolgt später über HACS als Custom Repository; dieses Repository wird nicht veröffentlicht.

## Status

Lokale Installationsfassung vorbereitet: Config Flow mit optionalem FlowStation-Login, DAPNET-HTTP-Client, WebSocket-Kommandos für SDS, SDS-Callout und DGNA, Empfängerlisten als Select-Entitäten und Lovelace-View-Vorlage. Keine Funkbefehle wurden zum Test ausgelöst. Der Home-Assistant-Laufzeittest und die visuelle Prüfung stehen noch aus und erfolgen gemeinsam auf der Zielinstanz.

## Sicherheit und Voraussetzung

Die beobachtete FlowStation `v0.4.0-0f4faa98` antwortet im lokalen LAN ohne Anmeldung. Die Integration unterstützt diesen vom Besitzer gewünschten Betriebsmodus; FlowStation-Login bleibt optional, falls aktiviert. Zugangsdaten nicht in dieses Repository kopieren. Der Betreiber hat den LAN-Zugriff ausdrücklich als vertrauenswürdig autorisiert.

## Einrichtung

1. HACS → Integrationen → Drei-Punkte-Menü → Benutzerdefinierte Repositories: später dieses öffentliche Repository als Integration hinzufügen.
2. FlowStation-Integration in HASS hinzufügen; Host, Port (8080), FlowStation-Benutzername und Passwort angeben.
3. Geräteoptionen öffnen und Empfänger pflegen. Format je Zeile: `Klarname|Kennung`; z.B. `Leitstelle|1234567`. Getrennte Listen für TETRA ISSI, DAPNET-Rufzeichen, DAPNET-Gruppen und TETRA-GSSI.
4. Es entstehen Select-Entitäten mit Option `Klarname — Kennung`. SDS/Callout/DAPNET-Dienste lösen die gewählte Option über die gespeicherte Liste zur Funkkennung auf.

## Dienste

- `flowstation.send_sds`: `recipient` (Option aus `select`-Entität) oder `dest_issi`, plus `message`.
- `flowstation.send_callout`: Empfänger plus `source_issi`, `incident`, `message`; optional `raw_hex`.
- `flowstation.send_dgna`: gespeicherte Optionen `radio`/`group` oder numerische Werte `issi`/`gssi`, dazu `mnemonic`, `attachment_mode`, `attach`.
- `flowstation.send_dapnet`: `text` plus `recipients`/`group_recipients` (Optionen aus Select-Entitäten); optional `emergency`.

Hinweis: Der FlowStation-WebSocket liefert für diese Operator-Kommandos keine per-Befehl-Zustellbestätigung. Die Integration sendet nie automatisch erneut, um doppelte Aussendungen zu vermeiden.

## Vor dem ersten Funkbetrieb

- Die Lovelace-Vorlage liegt unter `dashboard/flowstation.yaml`; sie ist ein View-Fragment und muss in ein Dashboard übernommen werden. Sie nutzt `custom:button-card`.
- Home-Assistant-Laufzeittest und visuelle Prüfung erfolgen nach Installation auf der Zielinstanz.
- Vor dem ersten produktiven Versand Empfänger, Kennungen und die FlowStation-Protokollwerte gemeinsam prüfen. Es gibt keine automatische Wiederholung bei unbestätigtem WebSocket-Versand.
