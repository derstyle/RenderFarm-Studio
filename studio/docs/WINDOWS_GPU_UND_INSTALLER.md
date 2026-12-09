# Windows – einfache Einrichtung und Hardwarecheck

1. ZIP vollständig entpacken, `INSTALL_WINDOWS.cmd` ausführen.
2. Im Installer entscheiden, ob eine Desktop-Verknüpfung erstellt wird: **J** oder **N**.
3. Programm über **RenderFarm Studio** im Startmenü starten. Ein .lnk mit Logo wird erstellt.
4. **Farm-Ordner auswählen** öffnet den Windows-Ordnerdialog. Er muss vorab im Explorer erreichbar sein. Ein Netzlaufwerk darf ein beliebiger lokaler Laufwerksbuchstabe oder UNC-Freigabe sein.
5. **Renderstation → Hardware jetzt prüfen** führt eine frische Systemabfrage durch. Bei NVIDIA wird `nvidia-smi` genutzt; Windows-CIM ist Fallback für den GPU-Namen/Treiber. Dessen AdapterRAM ist bei modernen GPUs nicht zuverlässig – daher bleibt VRAM ggf. unbekannt.
6. Ein echter KI-Videobenchmark erfordert ComfyUI, GPU-Treiber, kompatible Modelle und einen fertigen Renderauftrag.

**Installationsgrenzen:** Windows benötigt Python 3.10+ und PowerShell für die `.lnk`-Verknüpfung. Es gibt noch keinen signierten eigenständigen .exe-Installer.

**Alte Installation** nicht löschen, bis die neue tatsächlich startet und die Renderstation einen Auftragsdurchlauf erfolgreich abgeschlossen hat.
