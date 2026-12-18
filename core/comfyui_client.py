import time
from pathlib import Path
from urllib.parse import urljoin

import requests


class ComfyUIError(RuntimeError):
    pass


class ComfyUIClient:
    def __init__(self, base_url="http://127.0.0.1:8188", timeout=15):
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout

    def _url(self, path):
        return urljoin(self.base_url, path.lstrip("/"))

    def get_checkpoints(self):
        try:
            response = requests.get(self._url("/object_info/CheckpointLoaderSimple"), timeout=self.timeout)
            response.raise_for_status()
            info = response.json()["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"][0]
            return list(info)
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            raise ComfyUIError("Cannot connect to ComfyUI or read its checkpoints. Start ComfyUI and check its address.") from exc

    @staticmethod
    def build_workflow(prompt, negative_prompt, checkpoint, width=768, height=768, steps=24):
        import random
        return {
            "3": {"class_type": "KSampler", "inputs": {"seed": random.randint(1, 2**31 - 1), "steps": int(steps), "cfg": 7.0, "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0, "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["5", 0]}},
            "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
            "5": {"class_type": "EmptyLatentImage", "inputs": {"width": int(width), "height": int(height), "batch_size": 1}},
            "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
            "7": {"class_type": "CLIPTextEncode", "inputs": {"text": negative_prompt, "clip": ["4", 1]}},
            "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
            "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "OMNIX", "images": ["8", 0]}}
        }

    def generate(self, prompt, negative_prompt, checkpoint, width, height, steps, output_dir, status_callback=None):
        if not prompt.strip():
            raise ComfyUIError("Enter an image description first.")
        if not checkpoint:
            raise ComfyUIError("Choose a checkpoint in ComfyUI first.")
        try:
            response = requests.post(self._url("/prompt"), json={"prompt": self.build_workflow(prompt.strip(), negative_prompt.strip(), checkpoint, width, height, steps)}, timeout=self.timeout)
            response.raise_for_status()
            prompt_id = response.json().get("prompt_id")
            if not prompt_id:
                raise ComfyUIError("ComfyUI did not return a generation ID.")
            deadline = time.monotonic() + 900
            while time.monotonic() < deadline:
                result = requests.get(self._url(f"/history/{prompt_id}"), timeout=self.timeout)
                result.raise_for_status()
                history = result.json().get(prompt_id, {})
                images = [image for node in history.get("outputs", {}).values() for image in node.get("images", []) if image.get("filename")]
                if images:
                    output_dir = Path(output_dir)
                    output_dir.mkdir(parents=True, exist_ok=True)
                    item = images[0]
                    image_response = requests.get(self._url("/view"), params={"filename": item["filename"], "subfolder": item.get("subfolder", ""), "type": item.get("type", "output")}, timeout=60)
                    image_response.raise_for_status()
                    path = output_dir / f"omnix_{prompt_id[:8]}.png"
                    path.write_bytes(image_response.content)
                    return path
                if history.get("status", {}).get("status_str") == "error":
                    raise ComfyUIError("ComfyUI reported a generation error. Check its console.")
                if status_callback:
                    status_callback("Generating image... please wait")
                time.sleep(1)
            raise ComfyUIError("Image generation timed out after 15 minutes.")
        except requests.HTTPError as exc:
            detail = ""
            try:
                detail = exc.response.json().get("error", {}).get("message", "")
            except Exception:
                pass
            raise ComfyUIError(detail or f"ComfyUI HTTP error: {exc}") from exc
        except requests.RequestException as exc:
            raise ComfyUIError(f"Cannot connect to ComfyUI at {self.base_url.rstrip('/')}. Start its local server.") from exc