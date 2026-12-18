import os
import threading
import logging
import time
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
os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "60")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "300")


class ImageEngineError(RuntimeError):
    pass


def _proxy_diagnostics():
    """Log proxy types without exposing credentials or full proxy URLs."""
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        value = os.environ.get(key, "").strip()
        if value:
            scheme = value.split("://", 1)[0].lower() if "://" in value else "no-scheme"
            logger.info("Proxy variable %s is set (scheme=%s)", key, scheme)


def engine_status():
    try:
        import torch
        import diffusers
        cuda = torch.cuda.is_available()
        vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2) if cuda else 0
        try:
            import psutil
            ram_gb = round(psutil.virtual_memory().available / (1024 ** 3), 2)
        except ImportError:
            ram_gb = None
        return {"installed": True, "cuda": cuda,
                "gpu": torch.cuda.get_device_name(0) if cuda else "CPU",
                "vram_gb": vram_gb, "ram_available_gb": ram_gb,
                "torch": torch.__version__, "diffusers": diffusers.__version__}
    except ImportError:
        return {"installed": False, "cuda": False, "gpu": "Not installed"}


def _install_proxy_compatibility():
    """
    Filter unsupported SOCKS4 proxies from HTTPX2's discovered proxy map.
    On Windows, urllib/httpx2 can discover proxies from the system registry,
    not just environment variables, so editing os.environ alone is insufficient.
    SOCKS5 and HTTP(S) proxies are preserved.
    """
    try:
        import httpx2._client as httpx2_client
        if getattr(httpx2_client.get_environment_proxies, "_omnix_compatible", False):
            return
        original_get_proxies = httpx2_client.get_environment_proxies

        def get_compatible_proxies():
            proxies = original_get_proxies()
            compatible = {}
            for scheme, proxy in proxies.items():
                proxy_text = str(proxy).strip().lower()
                if proxy_text.startswith(("socks4://", "socks4a://")):
                    logger.warning(
                        "Ignoring unsupported SOCKS4 proxy discovered for %s. "
                        "Use SOCKS5 in the VPN app or enable full-tunnel VPN mode.",
                        scheme,
                    )
                    continue
                compatible[scheme] = proxy
            return compatible

        get_compatible_proxies._omnix_compatible = True
        httpx2_client.get_environment_proxies = get_compatible_proxies
        logger.info("HTTPX2 proxy compatibility filter installed")
    except Exception:
        logger.exception("Could not install HTTPX2 proxy compatibility filter")
        raise


def _proxy_diagnostics():
    """Report proxy schemes discovered by the same mechanism HTTPX2 uses."""
    try:
        import httpx2._client as httpx2_client
        proxies = httpx2_client.get_environment_proxies()
        if not proxies:
            logger.info("No HTTPX2 proxy configuration detected")
        for scheme, proxy in proxies.items():
            value = str(proxy).strip()
            proxy_scheme = value.split("://", 1)[0].lower() if "://" in value else "unknown"
            logger.info("HTTPX2 proxy detected for %s (scheme=%s)", scheme, proxy_scheme)
    except Exception:
        logger.exception("Proxy diagnostics failed")


def load_pipeline(status_callback=None):
    global _pipeline
    with _lock:
        if _pipeline is not None:
            return _pipeline
        try:
            import torch
            from diffusers import StableDiffusionPipeline
            _install_proxy_compatibility()
        except ImportError as exc:
            raise ImageEngineError("Image Engine is not installed. Close OMNIX and run setup_image_engine.bat.") from exc
        if not torch.cuda.is_available():
            raise ImageEngineError("NVIDIA CUDA was not detected. Run setup_image_engine.bat and check the NVIDIA driver.")
        if status_callback:
            status_callback("Preparing model download...")
        try:
            props = torch.cuda.get_device_properties(0)
            vram_gb = props.total_memory / (1024 ** 3)
            logger.info("Loading model %s; torch=%s; GPU=%s; VRAM=%.2f GB",
                        MODEL_ID, torch.__version__, props.name, vram_gb)
            _proxy_diagnostics()
            logger.info("Hugging Face cache: %s", CACHE_DIR)
            torch.backends.cuda.matmul.allow_tf32 = True
            pipe = StableDiffusionPipeline.from_pretrained(
                MODEL_ID,
                torch_dtype=torch.float16,
                use_safetensors=True,
                cache_dir=str(CACHE_DIR),
                low_cpu_mem_usage=True,
            )
            pipe.set_progress_bar_config(disable=True)
            pipe.enable_attention_slicing("max")
            pipe.enable_vae_slicing()
            if vram_gb <= 8.5:
                logger.info("Using sequential CPU offload for low-VRAM GPU")
                pipe.enable_sequential_cpu_offload()
            else:
                logger.info("Using model CPU offload")
                pipe.enable_model_cpu_offload()
            _pipeline = pipe
            logger.info("Pipeline loaded successfully")
            return _pipeline
        except Exception as exc:
            logger.exception("Model loading failed")
            raise ImageEngineError(
                f"Could not load image model: {exc}. Check VPN/proxy settings and logs/image_engine.log"
            ) from exc


def generate_image(prompt, negative_prompt="", width=512, height=512, steps=20,
                   guidance=7.0, seed=-1, status_callback=None):
    if not prompt or not prompt.strip():
        raise ImageEngineError("Enter an image description first.")
    width, height, steps = int(width), int(height), int(steps)
    if width not in (512, 768) or height not in (512, 768):
        raise ImageEngineError("Unsupported image size. Use 512 or 768 pixels.")
    if width * height > 512 * 768:
        raise ImageEngineError("This image size is too large for the safe generation profile.")
    if not 10 <= steps <= 35:
        raise ImageEngineError("Steps must be between 10 and 35.")
    logger.info("Generation requested: size=%sx%s steps=%s", width, height, steps)
    pipe = load_pipeline(status_callback)
    import torch
    import json
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if int(seed) < 0:
        seed = int(torch.randint(0, 2**31 - 1, (1,)).item())
    generator = torch.Generator(device="cuda").manual_seed(int(seed))
    if status_callback:
        status_callback("Generating image on NVIDIA GPU...")
    try:
        started = time.time()
        with torch.inference_mode():
            result = pipe(
                prompt=prompt.strip(),
                negative_prompt=negative_prompt.strip() or None,
                width=width,
                height=height,
                num_inference_steps=steps,
                guidance_scale=float(guidance),
                generator=generator,
            )
        image = result.images[0]
        path = OUTPUT_DIR / f"omnix_{seed}_{int(time.time())}.png"
        image.save(path)
        path.with_suffix(".json").write_text(json.dumps({
            "prompt": prompt, "negative_prompt": negative_prompt, "width": width,
            "height": height, "steps": steps, "guidance": guidance, "seed": seed
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("Image saved: %s; elapsed=%.1fs", path, time.time() - started)
        return path
    except Exception as exc:
        logger.exception("Image generation failed")
        if "out of memory" in str(exc).lower() or "cuda" in str(exc).lower():
            try:
                torch.cuda.empty_cache()
            except Exception:
                pass
        raise ImageEngineError(f"Image generation failed: {exc}. See logs/image_engine.log") from exc


def list_generations():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(OUTPUT_DIR.glob("omnix_*.png"), key=lambda path: path.stat().st_mtime, reverse=True)
