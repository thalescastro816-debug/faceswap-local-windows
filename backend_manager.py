from __future__ import annotations
import json, os, subprocess, sys
from pathlib import Path

class BackendManager:
    """Instala e inicia o FaceFusion em ambiente isolado."""
    def __init__(self):
        self.data_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "FaceSwapLocal"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.default_facefusion = self.data_dir / "engines" / "FaceFusion"
        self.settings_path = self.data_dir / "engines.json"
        self.settings = self._read_settings()

    def _read_settings(self):
        try:
            data = json.loads(self.settings_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def set_path(self, engine, path):
        self.settings[engine] = str(Path(path).expanduser().resolve())
        self.settings_path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")

    def get_path(self, engine):
        value = self.settings.get(engine)
        if value and Path(value).exists():
            return Path(value)
        if engine == "facefusion" and self.default_facefusion.exists():
            return self.default_facefusion
        return None

    @staticmethod
    def _python_for(folder):
        for candidate in (folder / ".venv" / "Scripts" / "python.exe",
                          folder / "venv" / "Scripts" / "python.exe",
                          folder / "env" / "python.exe"):
            if candidate.is_file():
                return candidate
        raise FileNotFoundError("Ambiente do FaceFusion não encontrado. Clique em Instalar FaceFusion.")

    def run_facefusion_installer(self):
        app_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
        installer = app_dir / "SETUP_FACEFUSION.bat"
        if not installer.is_file():
            raise FileNotFoundError("SETUP_FACEFUSION.bat não encontrado ao lado do EXE. Extraia o ZIP completo.")
        return subprocess.Popen(["cmd.exe", "/c", "start", "", str(installer)], cwd=str(app_dir), shell=False)

    def launch_facefusion(self):
        folder = self.get_path("facefusion")
        if not folder or not (folder / "facefusion.py").is_file():
            raise FileNotFoundError("FaceFusion ainda não está instalado. Clique em Instalar FaceFusion e aguarde.")
        python = self._python_for(folder)
        return subprocess.Popen([str(python), "facefusion.py", "run", "--execution-providers", "cpu", "--open-browser"],
                                cwd=str(folder), creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
