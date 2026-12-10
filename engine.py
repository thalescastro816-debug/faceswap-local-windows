from __future__ import annotations
import os, subprocess, tempfile, threading, urllib.request
from pathlib import Path
from typing import Callable, Optional
Progress = Optional[Callable[[int, str], None]]
MODEL_URL = "https://huggingface.co/CountFloyd/deepfake/resolve/main/inswapper_128.onnx"
MIN_MODEL_BYTES = 100 * 1024 * 1024

class ProcessingCancelled(Exception):
    pass

class FaceSwapEngine:
    def __init__(self):
        self.data_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "FaceSwapLocal"
        self.model_dir = self.data_dir / "models"
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self._cv2 = self._np = self._face_app = self._swapper = None
        self._providers = None
        self._lock = threading.Lock()

    @staticmethod
    def _check(cancel):
        if cancel.is_set(): raise ProcessingCancelled("Processamento cancelado pelo usuário.")

    @staticmethod
    def _notify(cb, value, text):
        if cb: cb(max(0, min(100, int(value))), text)

    def _download(self, cancel, progress):
        path = self.model_dir / "inswapper_128.onnx"
        if path.exists() and path.stat().st_size > MIN_MODEL_BYTES: return path
        path.unlink(missing_ok=True)
        part = path.with_suffix(".onnx.part")
        self._notify(progress, 4, "Baixando modelo Inswapper (aprox. 554 MB)...")
        done = 0
        try:
            req = urllib.request.Request(MODEL_URL, headers={"User-Agent": "FaceSwapLocal/1.0"})
            with urllib.request.urlopen(req, timeout=60) as response, part.open("wb") as out:
                total = int(response.headers.get("Content-Length") or 554 * 1024 * 1024)
                while True:
                    self._check(cancel)
                    chunk = response.read(1024 * 1024)
                    if not chunk: break
                    out.write(chunk); done += len(chunk)
                    self._notify(progress, 4 + int(22 * min(1, done / max(total, 1))),
                                 f"Baixando modelo: {done / 1048576:.0f} / {total / 1048576:.0f} MB")
            self._check(cancel)
            if part.stat().st_size < MIN_MODEL_BYTES:
                raise RuntimeError("Download do modelo incompleto. Verifique a conexão e tente novamente.")
            part.replace(path)
            return path
        except Exception:
            part.unlink(missing_ok=True); raise

    def _load_models(self, cancel, progress):
        if self._face_app is not None and self._swapper is not None: return
        with self._lock:
            if self._face_app is not None and self._swapper is not None: return
            self._check(cancel); self._notify(progress, 2, "Carregando bibliotecas...")
            try:
                import cv2, numpy as np, onnxruntime as ort, insightface
                from insightface.app import FaceAnalysis
            except Exception as exc:
                raise RuntimeError(f"Falha ao carregar as bibliotecas: {exc}") from exc
            self._cv2, self._np = cv2, np
            if "CUDAExecutionProvider" in ort.get_available_providers():
                providers, ctx = ["CUDAExecutionProvider", "CPUExecutionProvider"], 0
            else: providers, ctx = ["CPUExecutionProvider"], -1
            self._providers = providers
            root = self.data_dir / "insightface"; root.mkdir(parents=True, exist_ok=True)
            self._notify(progress, 5, "Preparando detector facial; os modelos serão baixados na primeira execução...")
            try:
                app = FaceAnalysis(name="buffalo_l", root=str(root), providers=providers)
                app.prepare(ctx_id=ctx, det_size=(640, 640))
            except Exception:
                if ctx != 0: raise
                self._notify(progress, 8, "Falha na GPU; tentando CPU...")
                app = FaceAnalysis(name="buffalo_l", root=str(root), providers=["CPUExecutionProvider"])
                app.prepare(ctx_id=-1, det_size=(640, 640))
                self._providers = ["CPUExecutionProvider"]
            self._check(cancel)
            model = self._download(cancel, progress)
            self._notify(progress, 29, "Carregando modelo de troca facial...")
            try:
                swapper = insightface.model_zoo.get_model(str(model), providers=self._providers, download=False)
            except Exception:
                if self._providers[0] != "CUDAExecutionProvider": raise
                swapper = insightface.model_zoo.get_model(str(model), providers=["CPUExecutionProvider"], download=False)
                self._providers = ["CPUExecutionProvider"]
            self._face_app, self._swapper = app, swapper
            self._notify(progress, 32, "Modelos prontos.")

    def _read(self, path):
        raw = self._np.fromfile(str(path), dtype=self._np.uint8)
        image = self._cv2.imdecode(raw, self._cv2.IMREAD_COLOR)
        if image is None: raise ValueError(f"Não foi possível abrir: {path}")
        return image

    @staticmethod
    def _largest(faces):
        if not faces: return None
        return max(faces, key=lambda f: max(0., float(f.bbox[2]-f.bbox[0])) * max(0., float(f.bbox[3]-f.bbox[1])))

    def _source_face(self, path):
        face = self._largest(self._face_app.get(self._read(path)))
        if face is None: raise ValueError("Nenhum rosto foi detectado na foto de origem. Escolha uma foto nítida.")
        return face

    def _natural_blend(self, original, swapped, face, color_state=None):
        """Harmonize swapped-face color and feather the boundary against the target."""
        cv2, np = self._cv2, self._np
        height, width = original.shape[:2]
        bbox = np.asarray(face.bbox, dtype=np.float32).reshape(-1)
        if bbox.size < 4:
            return swapped, color_state

        x1, y1, x2, y2 = [float(v) for v in bbox[:4]]
        face_width = max(1.0, x2 - x1)
        face_height = max(1.0, y2 - y1)
        if face_width < 12 or face_height < 12:
            return swapped, color_state

        center = (int(round((x1 + x2) * 0.5)), int(round(y1 + face_height * 0.53)))
        angle = 0.0
        keypoints = getattr(face, "kps", None)
        if keypoints is not None and len(keypoints) >= 2:
            dx = float(keypoints[1][0] - keypoints[0][0])
            dy = float(keypoints[1][1] - keypoints[0][1])
            if abs(dx) + abs(dy) > 1.0:
                angle = float(np.degrees(np.arctan2(dy, dx)))

        axes = (max(2, int(face_width * 0.53)), max(2, int(face_height * 0.58)))
        mask = np.zeros((height, width), dtype=np.uint8)
        cv2.ellipse(mask, center, axes, angle, 0, 360, 255, -1, cv2.LINE_AA)

        core_mask = np.zeros((height, width), dtype=np.uint8)
        core_axes = (max(2, int(axes[0] * 0.72)), max(2, int(axes[1] * 0.72)))
        cv2.ellipse(core_mask, center, core_axes, angle, 0, 360, 255, -1, cv2.LINE_AA)
        valid = core_mask > 0
        if int(valid.sum()) < 64:
            return swapped, color_state

        original_lab = cv2.cvtColor(original, cv2.COLOR_BGR2LAB).astype(np.float32)
        swapped_lab = cv2.cvtColor(swapped, cv2.COLOR_BGR2LAB).astype(np.float32)
        source_pixels = swapped_lab[valid]
        target_pixels = original_lab[valid]
        current_stats = np.concatenate((
            source_pixels.mean(axis=0), source_pixels.std(axis=0),
            target_pixels.mean(axis=0), target_pixels.std(axis=0)
        )).astype(np.float32)

        # Temporal smoothing helps avoid color/brightness flicker in videos.
        smooth_stats = current_stats if color_state is None else (
            0.82 * color_state + 0.18 * current_stats
        ).astype(np.float32)

        source_mean = smooth_stats[0:3]
        source_std = np.maximum(smooth_stats[3:6], 2.0)
        target_mean = smooth_stats[6:9]
        target_std = np.maximum(smooth_stats[9:12], 2.0)
        scale = np.clip(target_std / source_std, 0.65, 1.55)
        harmonized_lab = (swapped_lab - source_mean) * scale + target_mean
        harmonized_lab = (0.38 * swapped_lab) + (0.62 * harmonized_lab)
        harmonized_lab = np.clip(harmonized_lab, 0, 255).astype(np.uint8)
        harmonized = cv2.cvtColor(harmonized_lab, cv2.COLOR_LAB2BGR)

        feather_sigma = max(2.0, min(face_width, face_height) * 0.075)
        soft_mask = cv2.GaussianBlur(mask, (0, 0), sigmaX=feather_sigma, sigmaY=feather_sigma)
        alpha = (soft_mask.astype(np.float32) / 255.0)[..., None]
        blended = original.astype(np.float32) * (1.0 - alpha) + harmonized.astype(np.float32) * alpha
        return np.clip(blended, 0, 255).astype(np.uint8), smooth_stats

    def swap_image(self, source, target, output, cancel, progress=None, natural_blend=True):
        self._load_models(cancel, progress); self._check(cancel)
        self._notify(progress, 40, "Lendo as imagens...")
        source_face = self._source_face(source)
        image = self._read(target)
        face = self._largest(self._face_app.get(image))
        if face is None: raise ValueError("Nenhum rosto foi detectado na imagem de destino.")
        self._check(cancel); self._notify(progress, 72, "Aplicando a troca de rosto...")
        result = self._swapper.get(image, face, source_face, paste_back=True)
        if natural_blend:
            self._notify(progress, 84, "Harmonizando cor, iluminação e contorno do rosto...")
            result, _ = self._natural_blend(image, result, face)
        self._check(cancel)
        output = Path(output); output.parent.mkdir(parents=True, exist_ok=True)
        ok, encoded = self._cv2.imencode(".jpg", result, [int(self._cv2.IMWRITE_JPEG_QUALITY), 95])
        if not ok: raise RuntimeError("Não foi possível gerar JPG.")
        encoded.tofile(str(output)); self._notify(progress, 100, "Imagem salva em JPG.")
        return str(output)

    def _mux_audio(self, silent, original, output, cancel, progress):
        import imageio_ffmpeg
        command = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
                   "-i", str(silent), "-i", str(original), "-map", "0:v:0", "-map", "1:a?",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(output)]
        self._notify(progress, 94, "Recolocando o áudio original, quando disponível...")
        proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        while proc.poll() is None:
            if cancel.wait(.2):
                proc.terminate()
                try: proc.wait(timeout=3)
                except subprocess.TimeoutExpired: proc.kill()
                raise ProcessingCancelled("Processamento cancelado pelo usuário.")
        err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        if proc.returncode: raise RuntimeError(f"Falha ao exportar MP4: {err[-1600:]}")

    def swap_video(self, source, target, output, cancel, progress=None, natural_blend=True):
        self._load_models(cancel, progress); self._check(cancel)
        source_face = self._source_face(source)
        cv2 = self._cv2
        cap = cv2.VideoCapture(str(target))
        if not cap.isOpened(): raise ValueError("Não foi possível abrir o vídeo de destino.")
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
        if fps <= 0 or fps > 240: fps = 30.
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        if width <= 0 or height <= 0:
            cap.release(); raise ValueError("Não foi possível identificar a resolução do vídeo.")
        output = Path(output); output.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix="faceswap_", suffix=".mp4", dir=str(output.parent))
        os.close(fd); silent = Path(name); silent.unlink(missing_ok=True)
        writer = cv2.VideoWriter(str(silent), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
        if not writer.isOpened():
            cap.release(); silent.unlink(missing_ok=True); raise RuntimeError("Não foi possível iniciar a gravação MP4.")
        count = 0
        color_state = None
        try:
            try:
                while True:
                    self._check(cancel)
                    ok, frame = cap.read()
                    if not ok: break
                    original_frame = frame
                    face = self._largest(self._face_app.get(frame))
                    if face is not None:
                        frame = self._swapper.get(frame, face, source_face, paste_back=True)
                        if natural_blend:
                            frame, color_state = self._natural_blend(original_frame, frame, face, color_state)
                    else:
                        color_state = None
                    writer.write(frame); count += 1
                    if total: self._notify(progress, 34 + int(58 * min(1., count/total)), f"Processando vídeo: {count:,}/{total:,} quadros")
                    elif count % 10 == 0: self._notify(progress, 55, f"Processando vídeo: {count:,} quadros")
                if count == 0: raise RuntimeError("O vídeo não contém quadros processáveis.")
                self._check(cancel)
            finally:
                cap.release(); writer.release()
            self._mux_audio(silent, Path(target), output, cancel, progress)
            self._check(cancel); self._notify(progress, 100, "Vídeo salvo em MP4.")
            return str(output)
        except Exception:
            output.unlink(missing_ok=True); raise
        finally:
            silent.unlink(missing_ok=True)
