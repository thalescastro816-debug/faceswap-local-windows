from __future__ import annotations
import os, sys, queue, threading, traceback
from pathlib import Path

# PyInstaller --windowed may leave stdout/stderr as None on Windows.
# Some third-party libraries write to these streams while downloading/loading models.
_LOG_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "FaceSwapLocal" / "logs"
_LOG_DIR.mkdir(parents=True, exist_ok=True)
_LOG_FILE_PATH = _LOG_DIR / "faceswap.log"
_LOG_STREAM = _LOG_FILE_PATH.open("a", encoding="utf-8", buffering=1)
if sys.stdout is None:
    sys.stdout = _LOG_STREAM
if sys.stderr is None:
    sys.stderr = _LOG_STREAM

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from engine import FaceSwapEngine, ProcessingCancelled
from backend_manager import BackendManager

IMAGE_TYPES = [("Imagens", "*.jpg *.jpeg *.png *.webp *.bmp"), ("Todos", "*.*")]
VIDEO_TYPES = [("Vídeos", "*.mp4 *.mov *.mkv *.avi *.m4v *.webm"), ("Todos", "*.*")]

class FaceSwapApp:
    def __init__(self, root):
        self.root = root
        root.title("FaceSwap Local")
        root.geometry("900x820")
        root.minsize(760, 720)
        root.configure(bg="#10131A")
        self.engine = FaceSwapEngine()
        self.backends = BackendManager()
        self.events = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker = None
        self.forms = {}
        self.progress = tk.DoubleVar(value=0)
        self.status = tk.StringVar(value="Pronto para iniciar um novo trabalho.")
        self.natural_blend = tk.BooleanVar(value=True)
        self._styles()
        self._ui()
        root.after(120, self._poll)
        root.protocol("WM_DELETE_WINDOW", self._close)

    def _styles(self):
        s = ttk.Style()
        try: s.theme_use("clam")
        except tk.TclError: pass
        s.configure("TFrame", background="#10131A")
        s.configure("Card.TFrame", background="#191F2B")
        s.configure("TLabel", background="#10131A", foreground="#E9EDF5", font=("Segoe UI", 10))
        s.configure("Title.TLabel", background="#10131A", foreground="#FFFFFF", font=("Segoe UI", 23, "bold"))
        s.configure("Sub.TLabel", background="#10131A", foreground="#9AA7B9", font=("Segoe UI", 10))
        s.configure("CardTitle.TLabel", background="#191F2B", foreground="#FFFFFF", font=("Segoe UI", 12, "bold"))
        s.configure("Muted.TLabel", background="#191F2B", foreground="#9AA7B9", font=("Segoe UI", 9))
        s.configure("TNotebook.Tab", padding=(18, 11), font=("Segoe UI", 10, "bold"))
        s.configure("TEntry", fieldbackground="#0F141D", foreground="#FFFFFF", insertcolor="#FFFFFF", padding=9)
        s.configure("TButton", font=("Segoe UI", 9, "bold"), padding=(12, 9))
        s.configure("Primary.TButton", background="#4263EB", foreground="#FFFFFF")
        s.configure("Secondary.TButton", background="#293447", foreground="#E9EDF5")
        s.configure("Danger.TButton", background="#7C2D3A", foreground="#FFFFFF")
        s.configure("Horizontal.TProgressbar", troughcolor="#273142", background="#5878F7")

    def _ui(self):
        outer = ttk.Frame(self.root, padding=20)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="FACE SWAP", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Troca de rosto local • Imagem e vídeo • JPG / MP4",
                  style="Sub.TLabel").pack(anchor="w", pady=(3, 10))

        self.tabs = ttk.Notebook(outer)
        self.tabs.pack(fill="x")
        for mode, title in (("image", "Imagem → Imagem"), ("video", "Imagem → Vídeo")):
            frame = ttk.Frame(self.tabs, style="Card.TFrame", padding=16)
            self.tabs.add(frame, text=title)
            self.forms[mode] = self._form(frame, mode)
        self.tabs.bind("<<NotebookTabChanged>>", self._tab_changed)

        engines = ttk.Frame(outer, style="Card.TFrame", padding=12)
        engines.pack(fill="x", pady=(10, 0))
        ttk.Label(engines, text="MOTORES COMPLEMENTARES", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(engines, text="FaceFusion funciona em CPU, com processamento mais lento. VisoMaster requer NVIDIA/CUDA e fica indisponível neste notebook Intel UHD.", style="Muted.TLabel", wraplength=700).pack(anchor="w", pady=(4, 8))
        facefusion_row = ttk.Frame(engines, style="Card.TFrame")
        facefusion_row.pack(fill="x")
        ttk.Button(facefusion_row, text="Configurar FaceFusion…", style="Secondary.TButton", command=lambda: self._configure_backend("facefusion")).pack(side="left")
        ttk.Button(facefusion_row, text="Abrir FaceFusion", style="Primary.TButton", command=self._launch_facefusion).pack(side="left", padx=(8, 0))
        visomaster_row = ttk.Frame(engines, style="Card.TFrame")
        visomaster_row.pack(fill="x", pady=(7, 0))
        ttk.Button(visomaster_row, text="Configurar VisoMaster…", style="Secondary.TButton", command=lambda: self._configure_backend("visomaster")).pack(side="left")
        ttk.Button(visomaster_row, text="Abrir VisoMaster", style="Secondary.TButton", command=self._launch_visomaster).pack(side="left", padx=(8, 0))

        box = ttk.Frame(outer, style="Card.TFrame", padding=12)
        box.pack(fill="x", pady=(12, 0))
        ttk.Label(box, text="ARQUIVO DE SAÍDA", style="CardTitle.TLabel").pack(anchor="w")
        output_row = ttk.Frame(box, style="Card.TFrame")
        output_row.pack(fill="x", pady=(8, 0))
        self.output_entry = ttk.Entry(output_row, textvariable=self.forms["image"]["output"])
        self.output_entry.pack(side="left", fill="x", expand=True)
        self.output_button = ttk.Button(output_row, text="Escolher destino…", style="Secondary.TButton",
                                         command=self._browse_output)
        self.output_button.pack(side="left", padx=(8, 0))
        self.natural_blend_check = ttk.Checkbutton(
            box,
            text="Integração natural: harmonizar cor/iluminação e suavizar o contorno",
            variable=self.natural_blend
        )
        self.natural_blend_check.pack(anchor="w", pady=(9, 0))

        # The progress area is deliberately above the action buttons so it remains
        # visible on smaller displays and at Windows high-DPI scaling.
        prog = ttk.Frame(outer, style="Card.TFrame", padding=14)
        prog.pack(fill="x", pady=(12, 0))
        prog_header = ttk.Frame(prog, style="Card.TFrame")
        prog_header.pack(fill="x")
        ttk.Label(prog_header, text="PROGRESSO", style="CardTitle.TLabel").pack(side="left")
        self.progress_percent = tk.StringVar(value="0%")
        ttk.Label(prog_header, textvariable=self.progress_percent,
                  style="Muted.TLabel").pack(side="right")
        self.progress_bar = ttk.Progressbar(prog, variable=self.progress, maximum=100,
                                             mode="determinate", length=500)
        self.progress_bar.pack(fill="x", pady=(9, 7))
        ttk.Label(prog, textvariable=self.status, style="Muted.TLabel",
                  wraplength=690).pack(anchor="w")

        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(12, 0))
        self.start_button = ttk.Button(controls, text="PROCESSAR", style="Primary.TButton",
                                       command=self._start)
        self.start_button.pack(side="left")
        self.new_button = ttk.Button(controls, text="NOVO TRABALHO", style="Secondary.TButton",
                                     command=self._new)
        self.new_button.pack(side="left", padx=9)
        self.cancel_button = ttk.Button(controls, text="CANCELAR", style="Danger.TButton",
                                        command=self._cancel, state="disabled")
        self.cancel_button.pack(side="right")

        ttk.Label(outer,
                  text="Use somente imagens e vídeos que você tenha autorização para editar. O processamento ocorre neste computador.",
                  style="Sub.TLabel", wraplength=700).pack(anchor="w", pady=(10, 0))

    def _configure_backend(self, engine):
        title = "FaceFusion" if engine == "facefusion" else "VisoMaster"
        path = filedialog.askdirectory(title=f"Selecione a pasta do {title}")
        if path:
            self.backends.set_path(engine, path)
            messagebox.showinfo(title, f"Pasta configurada:\n{path}")

    def _launch_facefusion(self):
        try:
            self.backends.launch_facefusion()
            self.status.set("FaceFusion iniciado em processo separado (CPU).")
        except Exception as exc:
            messagebox.showerror("FaceFusion", str(exc))

    def _launch_visomaster(self):
        try:
            self.backends.launch_visomaster()
            self.status.set("VisoMaster iniciado em processo separado.")
        except Exception as exc:
            messagebox.showwarning("VisoMaster indisponível", str(exc))

    def _form(self, parent, mode):
        state = {k: tk.StringVar() for k in ("source", "target", "output")}
        ttk.Label(parent, text="1. FOTO COM O ROSTO (ORIGEM)", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(parent, text="Escolha uma foto nítida do rosto que será aplicado.", style="Muted.TLabel").pack(anchor="w", pady=(3, 8))
        row = ttk.Frame(parent, style="Card.TFrame"); row.pack(fill="x", pady=(0, 16))
        ttk.Entry(row, textvariable=state["source"]).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Procurar…", command=lambda: self._source(state)).pack(side="left", padx=8)
        video = mode == "video"
        ttk.Label(parent, text="2. VÍDEO DE DESTINO" if video else "2. IMAGEM DE DESTINO",
                  style="CardTitle.TLabel").pack(anchor="w")
        desc = "Escolha o vídeo que receberá o rosto. O áudio será preservado quando disponível." if video else "Escolha a imagem que receberá o rosto."
        ttk.Label(parent, text=desc, style="Muted.TLabel").pack(anchor="w", pady=(3, 8))
        row2 = ttk.Frame(parent, style="Card.TFrame"); row2.pack(fill="x")
        ttk.Entry(row2, textvariable=state["target"]).pack(side="left", fill="x", expand=True)
        ttk.Button(row2, text="Procurar…", command=lambda: self._target(state, video)).pack(side="left", padx=8)
        return state

    def _mode(self):
        return "image" if self.tabs.index(self.tabs.select()) == 0 else "video"

    def _tab_changed(self, _=None):
        self.output_entry.configure(textvariable=self.forms[self._mode()]["output"])

    def _source(self, state):
        p = filedialog.askopenfilename(title="Escolha a foto do rosto", filetypes=IMAGE_TYPES)
        if p: state["source"].set(p)

    def _target(self, state, video):
        p = filedialog.askopenfilename(title="Escolha o vídeo de destino" if video else "Escolha a imagem de destino",
                                       filetypes=VIDEO_TYPES if video else IMAGE_TYPES)
        if p:
            state["target"].set(p)
            suffix = "_face_swap.mp4" if video else "_face_swap.jpg"
            candidate = Path(p).with_name(Path(p).stem + suffix)
            n = 2
            while candidate.exists():
                candidate = Path(p).with_name(f"{Path(p).stem}_face_swap_{n}{'.mp4' if video else '.jpg'}")
                n += 1
            state["output"].set(str(candidate))

    def _browse_output(self):
        mode = self._mode(); state = self.forms[mode]; video = mode == "video"
        p = filedialog.asksaveasfilename(title="Salvar resultado",
            initialfile=Path(state["output"].get()).name if state["output"].get() else ("resultado.mp4" if video else "resultado.jpg"),
            defaultextension=".mp4" if video else ".jpg",
            filetypes=[("MP4", "*.mp4")] if video else [("JPG", "*.jpg")])
        if p: state["output"].set(p)

    def _start(self):
        if self.worker and self.worker.is_alive(): return
        mode = self._mode(); state = self.forms[mode]
        source, target, output = (state[k].get().strip() for k in ("source", "target", "output"))
        video = mode == "video"; ext = ".mp4" if video else ".jpg"
        if not source or not Path(source).is_file():
            messagebox.showwarning("Foto de origem", "Escolha uma foto de origem válida."); return
        if not target or not Path(target).is_file():
            messagebox.showwarning("Destino", "Escolha uma imagem ou vídeo de destino válido."); return
        if not output:
            output = str(Path(target).with_name(Path(target).stem + ("_face_swap.mp4" if video else "_face_swap.jpg")))
            state["output"].set(output)
        if Path(output).suffix.lower() != ext:
            messagebox.showwarning("Formato", f"O resultado precisa ser {ext}."); return
        if Path(output).resolve() in (Path(source).resolve(), Path(target).resolve()):
            messagebox.showwarning("Destino inválido", "A saída não pode substituir os arquivos originais."); return
        if Path(output).exists() and not messagebox.askyesno("Substituir arquivo?", f"{output}\n\nDeseja substituir?"): return
        self.cancel_event = threading.Event()
        self.progress.set(0); self.progress_percent.set("0%"); self.status.set("Iniciando processamento…")
        self.start_button.configure(state="disabled"); self.new_button.configure(state="disabled")
        self.cancel_button.configure(state="normal"); self.output_button.configure(state="disabled")
        fn = self.engine.swap_video if video else self.engine.swap_image
        self.worker = threading.Thread(
            target=self._work,
            args=(fn, source, target, output, self.cancel_event, self.natural_blend.get()),
            daemon=True
        )
        self.worker.start()

    def _work(self, fn, source, target, output, cancel, natural_blend):
        def cb(value, message): self.events.put(("progress", value, message))
        try: self.events.put(("success", fn(source, target, output, cancel, cb, natural_blend)))
        except ProcessingCancelled: self.events.put(("cancelled",))
        except Exception as exc:
            details = traceback.format_exc()
            try:
                with _LOG_FILE_PATH.open("a", encoding="utf-8") as log:
                    log.write("\n--- ERRO DE PROCESSAMENTO ---\n")
                    log.write(details)
                    log.write("\n")
            except Exception:
                pass
            self.events.put(("error", str(exc), str(_LOG_FILE_PATH)))

    def _poll(self):
        try:
            while True:
                e = self.events.get_nowait()
                if e[0] == "progress":
                    self.progress.set(e[1])
                    self.progress_percent.set(f"{int(e[1])}%")
                    self.status.set(e[2])
                elif e[0] == "success":
                    self.progress.set(100); self.progress_percent.set("100%"); self.status.set("Concluído: " + e[1]); self._finish()
                    messagebox.showinfo("Concluído", "Arquivo salvo:\n" + e[1])
                elif e[0] == "cancelled": self.status.set("Processamento cancelado."); self._finish()
                elif e[0] == "error":
                    self.status.set("Erro no processamento."); self._finish()
                    messagebox.showerror("Erro", f"{e[1]}\n\nDetalhes registrados em:\n{e[2]}")
        except queue.Empty: pass
        if self.root.winfo_exists(): self.root.after(120, self._poll)

    def _finish(self):
        self.worker = None
        self.start_button.configure(state="normal"); self.new_button.configure(state="normal")
        self.cancel_button.configure(state="disabled"); self.output_button.configure(state="normal")

    def _cancel(self):
        if self.worker and self.worker.is_alive():
            self.cancel_event.set(); self.cancel_button.configure(state="disabled")
            self.status.set("Cancelando no próximo ponto seguro…")

    def _new(self):
        if self.worker and self.worker.is_alive():
            messagebox.showwarning("Em andamento", "Cancele ou aguarde o processamento."); return
        for v in self.forms[self._mode()].values(): v.set("")
        self.progress.set(0); self.progress_percent.set("0%"); self.status.set("Campos limpos. Pronto para novo trabalho.")

    def _close(self):
        if self.worker and self.worker.is_alive():
            if messagebox.askyesno("Sair", "Cancelar o processamento e fechar?"):
                self.cancel_event.set(); self.root.after(250, self._wait_close)
            return
        self.root.destroy()

    def _wait_close(self):
        if self.worker and self.worker.is_alive(): self.root.after(250, self._wait_close)
        else: self.root.destroy()

def main():
    root = tk.Tk()
    FaceSwapApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
