# Sicher von Studio 1.8.x auf Unified Alpha 0.5 umsteigen

1. Alte 1.8.x-Installation **nicht** löschen; vorerst auch keinen Farm-Pfad in ihr ändern.
2. Die Unified Alpha 0.5 parallel installieren. Sie nutzt ihren eigenen Konfigurationsordner und den versteckten Unterordner `.renderfarm-unified-alpha-05` in der gewählten Farm-Basis.
3. Für erste Tests Solo oder zwei Unified-0.5-Clients auf einem **frischen Basisordner** konfigurieren.
4. Den kleinen Farm-Speichertest durchführen. Dann einen Kommunikationstest mit eindeutigem Titel senden. Eine Textdatei ist kein Video.
5. Erst wenn die beiden neu eingerichteten Stationen sich gegenseitig in der Liste sehen, einen kontrollierten ComfyUI-Clip beauftragen.
6. Die alte 1.8.x-Queue und die Modelle-/Softwareordner bleiben getrennt. Eine automatische Übernahme alter Shots, Presets oder Projekte findet **nicht** statt.

**Ist ein alter Worker offline?** Das ist für die isolierte Alpha 0.5 unproblematisch, solange er nicht explizit auf den neuen Queue-Bereich konfiguriert wird. In der alten Farm verbliebene Aufgaben können beim alten Receiver später noch aktiv werden – also alte Queue nicht als entsorgt annehmen.
