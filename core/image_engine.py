import os
import threading
import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models"
CACHE_DIR = MODEL_DIR / "huggingface"
OUTPUT_DIR = ROOT / "generated_images"
MODEL_ID = "stable-diffusion-v1-5/stable-diffusion-v1-5"
_pipeline = None
_lock = threading.Lock()
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=str(LOG_DIR / "image_engine.log"), level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8")
logger = logging.getLogger("omnix.image_engine")

os.environ.setdefault("HF_HOME", str(CACHE_DIR))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(CACHE_DIR / "hub"))
# Hugging Face Hub and Requests honor standard system proxy variables.
# A Windows-level VPN works automatically; proxy URLs can be supplied through
# HTTP_PROXY / HTTPS_PROXY / ALL_PROXY without hardcoding credentials here.
os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "60")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "300")


class ImageEngineError(RuntimeError):
    pass


def engine_status():
    try:
        import torch
        import diffusers
        return {"installed": True, "cuda": torch.cuda.is_available(),
                "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
                "torch": torch.__version__, "diffusers": diffusers.__version__}
    except ImportError:
        return {"installed": False, "cuda": False, "gpu": "Not installed"}


def load_pipeline(status_callback=None):
    global _pipeline
    with _lock:
        if _pipeline is not None:
            return _pipeline
        try:
            import torch
            from diffusers import StableDiffusionPipeline
        except ImportError as exc:
            raise ImageEngineError("Image Engine is not installed. Close OMNIX and run setup_image_engine.bat.") from exc
        if not torch.cuda.is_available():
            raise ImageEngineError("NVIDIA CUDA was not detected. Install the NVIDIA driver and CUDA-enabled PyTorch using setup_image_engine.bat.")
        if status_callback:
            status_callback("Loading image model (first launch downloads several GB)...")
        try:
            logger.info("Loading model %s; torch=%s cuda=%s", MODEL_ID, torch.__version__, torch.cuda.get_device_name(0))
            logger.info("Network proxy configured: http=%s https=%s all=%s",
                        bool(os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")),
                        bool(os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")),
                        bool(os.environ.get("ALL_PROXY") or os.environ.get("all_proxy")))
            logger.info("Hugging Face cache: %s", CACHE_DIR)
            pipe = StableDiffusionPipeline.from_pretrained(
                MODEL_ID, torch_dtype=torch.float16, use_safetensors=True,
                cache_dir=str(CACHE_DIR),
            )
            pipe.enable_attention_slicing()
            pipe.enable_vae_slicing()
            pipe.enable_model_cpu_offload()
            _pipeline = pipe
            logger.info("Pipeline loaded with model CPU offload")
            return _pipeline
        except Exception as exc:
            logger.exception("Model loading failed; check VPN/proxy connectivity and available RAM/VRAM")
            raise ImageEngineError(f"Could not load image model: {exc}. See logs/image_engine.log") from exc


def generate_image(prompt, negative_prompt="", width=512, height=512, steps=25, guidance=7.5, seed=-1, status_callback=None):
    if not prompt.strip():
        raise ImageEngineError("Enter an image description first.")
    logger.info("Generation requested: size=%sx%s steps=%s", width, height, steps)
    pipe = load_pipeline(status_callback)
    import torch
    import json
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if int(seed) < 0:
        seed = int(torch.randint(0, 2**31 - 1, (1,)).item())
    generator = torch.Generator(device="cuda").manual_seed(int(seed))
    if status_callback:
        status_callback("Generating image on your NVIDIA GPU...")
    try:
        result = pipe(prompt=prompt.strip(), negative_prompt=negative_prompt.strip() or None,
                      width=int(width), height=int(height), num_inference_steps=int(steps),
                      guidance_scale=float(guidance), generator=generator)
        image = result.images[0]
        path = OUTPUT_DIR / f"omnix_{seed}_{int(__import__('time').time())}.png"
        image.save(path)
        path.with_suffix(".json").write_text(json.dumps({
            "prompt": prompt, "negative_prompt": negative_prompt, "width": width,
            "height": height, "steps": steps, "guidance": guidance, "seed": seed
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        return path
    except Exception as exc:
        logger.exception("Image generation failed")
        if "out of memory" in str(exc).lower():
            try:
                torch.cuda.empty_cache()
            except Exception:
                pass
        raise ImageEngineError(f"Image generation failed: {exc}. See logs/image_engine.log") from exc


def list_generations():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(OUTPUT_DIR.glob("omnix_*.png"), key=lambda path: path.stat().st_mtime, reverse=True)