from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


class BackendManager:
    """Launch optional third-party engines in isolated installations."""

    def __init__(self):
        self.data_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "FaceSwapLocal"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.settings_path = self.data_dir / "engines.json"
        self.settings = self._read_settings()

    def _read_settings(self):
        try:
            data = json.loads(self.settings_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def set_path(self, engine: str, path: str):
        self.settings[engine] = str(Path(path).expanduser().resolve())
        self.settings_path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")

    def get_path(self, engine: str) -> Path | None:
        value = self.settings.get(engine)
        if not value:
            return None
        path = Path(value)
        return path if path.exists() else None

    @staticmethod
    def has_nvidia_gpu() -> bool:
        return shutil.which("nvidia-smi") is not None

    @staticmethod
    def _python_for(folder: Path) -> str:
        candidates = [
            folder / ".venv" / "Scripts" / "python.exe",
            folder / "venv" / "Scripts" / "python.exe",
            folder / "env" / "python.exe",
        ]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
        return sys.executable

    def launch_facefusion(self):
        folder = self.get_path("facefusion")
        if not folder or not (folder / "facefusion.py").is_file():
            raise FileNotFoundError("Configure a pasta do FaceFusion que contém facefusion.py.")
        python = self._python_for(folder)
        return subprocess.Popen(
            [python, "facefusion.py", "run", "--execution-providers", "cpu", "--open-browser"],
            cwd=str(folder),
        )

    def launch_visomaster(self):
        if not self.has_nvidia_gpu():
            raise RuntimeError(
                "O VisoMaster enviado foi preparado para NVIDIA/CUDA. "
                "Este computador usa Intel UHD e não possui nvidia-smi; "
                "o motor não é compatível com este hardware."
            )
        folder = self.get_path("visomaster")
        if not folder:
            raise FileNotFoundError("Configure a pasta do VisoMaster.")
        start_bat = folder / "Start.bat"
        if start_bat.is_file():
            return subprocess.Popen(
                ["cmd.exe", "/c", "start", '"VisoMaster"', str(start_bat)],
                cwd=str(folder),
            )
        if (folder / "main.py").is_file():
            python = self._python_for(folder)
            return subprocess.Popen([python, "main.py"], cwd=str(folder))
        raise FileNotFoundError("Não encontrei Start.bat nem main.py na pasta do VisoMaster.")
