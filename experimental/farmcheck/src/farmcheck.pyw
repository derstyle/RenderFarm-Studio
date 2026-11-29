#!/usr/bin/env python3
"""Cross-platform GUI to test an existing RenderFarm Studio installation, without modifying it."""
from __future__ import annotations
import datetime as dt
import json
import os
from pathlib import Path
import queue
import socket
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from uuid import uuid4

VERSION = "0.1.0"
APP = "RenderFarm Studio | Farmcheck"


def check_shared_folder(folder):
    """Read-only inventory; a single random temp probe is created and removed."""
    root = Path(os.path.expandvars(os.path.expanduser(folder))).resolve()
    if not root.is_dir():
        raise ValueError("Gemeinsamer Speicherordner ist nicht erreichbar.")
    found = {name: (root / name).is_dir() for name in ("01_INBOX", "02_STATUS", "03_FINISHED")}
    token = root / (".renderfarm_writecheck_" + uuid4().hex)
    try:
        with token.open("x", encoding="utf-8") as out:
            out.write("RenderFarm write check\n")
        if token.read_text(encoding="utf-8") != "RenderFarm write check\n":
            raise OSError("Die Schreibprobe konnte nicht korrekt gelesen werden.")
    finally:
        token.unlink(missing_ok=True)
    return root, found


def api_json(url, route, *, data=None, timeout=8):
    url = url.rstrip("/")
    parsed = urlsplit(url)
    if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost") or not parsed.port or parsed.username or parsed.password or parsed.path not in ("", "/"):
        raise ValueError("Nur lokales ComfyUI (localhost/127.0.0.1 mit Port) erlaubt.")
    payload = None if data is None else json.dumps(data).encode("utf-8")
    req = Request(url + route, data=payload,
                  headers={"Content-Type": "application/json"} if data is not None else {})
    with urlopen(req, timeout=timeout) as response:
        return json.load(response)


def check_comfy(url):
    stats = api_json(url, "/system_stats")
    nodes = api_json(url, "/object_info", timeout=20)
    devices = stats.get("devices", [])
    info = []
    for dev in devices:
        name = str(dev.get("name", dev.get("type", "GPU/Gerät")))
        vram = dev.get("vram_total")
        info.append(name + (f" ({vram / 1024**3:.1f} GiB VRAM)" if isinstance(vram, (float, int)) else ""))
    return info, len(nodes), ("UNETLoader" in nodes or "UnetLoaderGGUF" in nodes)


def load_api_workflow(filename):
    with open(filename, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Workflow muss ein JSON-Objekt sein.")
    if "nodes" in data:
        raise ValueError("Das ist ein UI-Workflow. In ComfyUI bitte als API-Workflow speichern.")
    if not data or not all(isinstance(node, dict) and "class_type" in node for node in data.values()):
        raise ValueError("Ungültiges ComfyUI-API-Workflow-JSON (class_type fehlt).")
    return data


def submit_workflow(url, workflow):
    result = api_json(url, "/prompt", data={"prompt": workflow, "client_id": uuid4().hex}, timeout=30)
    prompt_id = result.get("prompt_id")
    if not prompt_id:
        raise ValueError("ComfyUI hat keine Prompt-ID bestätigt: " + json.dumps(result, ensure_ascii=False)[:400])
    return prompt_id


def get_history(url, prompt_id):
    return api_json(url, "/history/" + str(prompt_id), timeout=10)


class Farmcheck:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP + " " + VERSION)
        self.root.geometry("940x720")
        self.root.minsize(700, 560)
        self.root.configure(bg="#0b1526")
        self.events = queue.Queue()
        self.busy = False
        frame = tk.Frame(self.root, bg="#0b1526", padx=20, pady=14)
        frame.pack(fill="both", expand=True)
        def heading(title):
            tk.Label(frame, text=title, bg="#0b1526", fg="#eff7ff", font=("Arial", 15, "bold"), anchor="w").pack(fill="x", pady=(14, 7))
        tk.Label(frame, text="RenderFarm Studio – Live-Verbindungstest", fg="#20d5e5", bg="#0b1526", font=("Arial", 19, "bold"), anchor="w").pack(fill="x")
        tk.Label(frame, text="Testet die BESTEHENDE Studio-Installation. Keine Änderungen an App, Queue, Jobs oder Modellen. Kein Autostart.",
                 fg="#b6cadb", bg="#0b1526", anchor="w", wraplength=840).pack(fill="x", pady=(6, 0))
        heading("1 · Gemeinsamer Farm-Ordner (NAS / Netzlaufwerk / Cloud-Freigabe)")
        self.folder = tk.StringVar(value=self.guess_folder())
        self.line(frame, self.folder, "Ordner wählen", self.choose_folder)
        heading("2 · Lokales ComfyUI / GPU")
        self.endpoint = tk.StringVar(value="http://127.0.0.1:8188")
        self.line(frame, self.endpoint, None, None)
        heading("3 · Echter GPU-Render (optional, nur mit freigegebenem API-Workflow)")
        self.workflow = tk.StringVar()
        self.line(frame, self.workflow, "API-Workflow wählen", self.choose_workflow)
        tk.Label(frame, text="Ein Render-Test erzeugt einen echten ComfyUI-Auftrag auf DIESEM Rechner, nicht in der Farm-Queue.",
                 fg="#ffcb81", bg="#0b1526", anchor="w").pack(fill="x", pady=(4, 8))
        buttons = tk.Frame(frame, bg="#0b1526")
        buttons.pack(fill="x", pady=(5, 12))
        self.add_button(buttons, "NAS + ComfyUI prüfen", lambda: self.run(self.check_all))
        self.add_button(buttons, "GPU-Render testen", self.confirm_render)
        self.add_button(buttons, "Bericht speichern", self.save_report)
        heading("Prüfprotokoll")
        self.log_view = scrolledtext.ScrolledText(frame, bg="#0e2034", fg="#e5f3ff", insertbackground="white", font=("Consolas", 10), wrap="word")
        self.log_view.pack(fill="both", expand=True)
        self.log("Bereit. Bitte zuerst NAS + ComfyUI prüfen.")
        self.root.after(120, self.drain_events)

    @staticmethod
    def guess_folder():
        guesses = ([r"X:\GhostCloud\RenderFarm", r"Z:\GhostCloud\RenderFarm", r"\\fritz.box\FRITZ.NAS\GhostCloud\RenderFarm"]
                   if os.name == "nt" else ["~/RenderFarm_NAS/GhostCloud/RenderFarm", "/mnt/renderfarm", "/media/RenderFarm"])
        for entry in guesses:
            if Path(os.path.expanduser(entry)).is_dir():
                return entry
        return ""

    def line(self, parent, value, button_text, callback):
        line = tk.Frame(parent, bg="#0b1526")
        line.pack(fill="x")
        tk.Entry(line, textvariable=value, font=("Arial", 11), bg="#132b45", fg="white", insertbackground="white", relief="flat").pack(side="left", fill="x", expand=True, ipady=7)
        if callback:
            self.add_button(line, button_text, callback)

    @staticmethod
    def add_button(parent, title, callback):
        tk.Button(parent, text=title, command=callback, bg="#0d5567", fg="white", activebackground="#197287",
                  activeforeground="white", relief="flat", padx=12, pady=7).pack(side="left", padx=(8, 0))

    def choose_folder(self):
        candidate = filedialog.askdirectory(title="Gemeinsamen Farm-Ordner wählen")
        if candidate:
            self.folder.set(candidate)

    def choose_workflow(self):
        candidate = filedialog.askopenfilename(title="ComfyUI API-Workflow", filetypes=[("JSON", "*.json")])
        if candidate:
            self.workflow.set(candidate)

    def log(self, text):
        stamp = dt.datetime.now().strftime("%H:%M:%S")
        self.log_view.insert("end", f"[{stamp}] {text}\n")
        self.log_view.see("end")

    def worker_log(self, text):
        self.events.put(("log", str(text)))

    def run(self, func):
        if self.busy:
            messagebox.showinfo("RenderFarm", "Es läuft bereits eine Prüfung.")
            return
        self.busy = True
        folder, url, workflow = self.folder.get(), self.endpoint.get(), self.workflow.get()
        def task():
            try:
                func(folder, url, workflow)
            except Exception as exc:
                self.worker_log("FEHLER: " + str(exc))
            finally:
                self.events.put(("done", ""))
        threading.Thread(target=task, daemon=True).start()

    def check_all(self, folder, url, workflow):
        self.worker_log("Prüfe gemeinsamen Speicher …")
        try:
            root, dirs = check_shared_folder(folder)
            self.worker_log("NAS/Laufwerk: OK – Lesen und Schreiben: " + str(root))
            for name, present in dirs.items():
                self.worker_log(("OK" if present else "HINWEIS – nicht gefunden") + ": " + name)
            if not all(dirs.values()):
                self.worker_log("Achtung: Farm-Queue nicht vollständig sichtbar. Prüfe, ob alle Stationen denselben BASISORDNER verwenden.")
        except Exception as exc:
            self.worker_log("NAS/Laufwerk: FEHLER – " + str(exc))
        self.worker_log("Prüfe ComfyUI / GPU …")
        try:
            devices, count, loader = check_comfy(url)
            self.worker_log("ComfyUI: ONLINE, " + str(count) + " Node-Typen erkannt")
            for device in devices:
                self.worker_log("Hardware: " + device)
            self.worker_log("Modell-Loader gefunden: " + ("JA" if loader else "NEIN – Workflow prüfen"))
        except Exception as exc:
            self.worker_log("ComfyUI: FEHLER – " + str(exc))
        self.worker_log("Prüfung abgeschlossen. GPU-Render benötigt einen separaten Klick.")

    def confirm_render(self):
        filename = self.workflow.get()
        if not filename:
            messagebox.showwarning("API-Workflow erforderlich", "Bitte zuerst einen gültigen ComfyUI-API-Workflow auswählen.")
            return
        if not messagebox.askyesno("Echten GPU-Render starten?", "Das startet jetzt einen ECHTEN Job im lokalen ComfyUI. GPU, Speicher und Modell werden verwendet.\n\nFortsetzen?"):
            return
        self.run(self.render_test)

    def render_test(self, folder, url, filename):
        workflow = load_api_workflow(filename)
        self.worker_log("API-Workflow: " + str(len(workflow)) + " Nodes – starte GPU-Test …")
        task_id = submit_workflow(url, workflow)
        self.worker_log("ComfyUI Prompt-ID: " + task_id)
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            time.sleep(3)
            history = get_history(url, task_id)
            if task_id not in history:
                continue
            result = history[task_id]
            status = result.get("status", {})
            errors = [event for event in status.get("messages", []) if isinstance(event, (tuple, list)) and event and event[0] == "execution_error"]
            if errors or status.get("status_str") == "error":
                self.worker_log("GPU-Render: FEHLER. Prüfe ComfyUI-Log und fehlende Nodes/Modelle.")
            elif status.get("completed") or status.get("status_str") == "success":
                self.worker_log("GPU-Render: ERFOLGREICH! ComfyUI meldet Abschluss.")
                self.worker_log("Ergebnisse in ComfyUI / output prüfen; dies bestätigt noch nicht die Farm-Queue.")
            else:
                self.worker_log("GPU-Render beendet, Status: " + str(status.get("status_str", "unbekannt")))
            return
        self.worker_log("Zeitlimit für Beobachtung erreicht. Job kann in ComfyUI weiterlaufen; wurde NICHT abgebrochen.")

    def drain_events(self):
        try:
            while True:
                event, info = self.events.get_nowait()
                if event == "log": self.log(info)
                elif event == "done": self.busy = False
        except queue.Empty:
            pass
        self.root.after(120, self.drain_events)

    def save_report(self):
        path = filedialog.asksaveasfilename(title="Prüfbericht speichern", defaultextension=".txt", filetypes=[("Textdatei", "*.txt")])
        if path:
            Path(path).write_text(self.log_view.get("1.0", "end-1c"), encoding="utf-8")
            self.log("Bericht gespeichert. Vor dem Weitergeben bitte Pfade und Gerätenamen prüfen.")

    def mainloop(self):
        self.root.mainloop()


if __name__ == "__main__":
    Farmcheck().mainloop()