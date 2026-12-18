import json
import os
import queue
import subprocess
import threading
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image

from core.image_engine import OUTPUT_DIR, engine_status, generate_image, list_generations


class ImageGeneratorWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.events = queue.Queue()
        self.busy = False
        self.preview = None
        self.current_path = None
        self.title("OMNIX Image Studio")
        self.geometry("1060x760")
        self.minsize(820, 620)
        self.configure(fg_color="#101114")
        self.transient(parent)
        self._build_ui()
        self.after(100, self._process_events)
        self.refresh_status()
        self.refresh_history()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(self, fg_color="#17191e", corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(header, text="OMNIX IMAGE STUDIO", font=ctk.CTkFont(size=21, weight="bold"), text_color="#f3f4f6").pack(side="left", padx=20, pady=15)
        self.engine_label = ctk.CTkLabel(header, text="Checking local engine...", text_color="#9ca3af")
        self.engine_label.pack(side="left", padx=12)
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=16, pady=14)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(body, fg_color="#17191e", corner_radius=12)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(left, text="Prompt", text_color="#f3f4f6", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=14, pady=(14, 5))
        self.prompt = ctk.CTkTextbox(left, height=135, fg_color="#20232a", wrap="word")
        self.prompt.pack(fill="x", padx=14, pady=(0, 10))
        self.prompt.insert("1.0", "A cinematic mountain landscape at sunset, realistic photography, detailed atmosphere")
        ctk.CTkLabel(left, text="Negative prompt", text_color="#9ca3af").pack(anchor="w", padx=14)
        self.negative = ctk.CTkTextbox(left, height=65, fg_color="#20232a", wrap="word")
        self.negative.pack(fill="x", padx=14, pady=(5, 10))
        self.negative.insert("1.0", "blurry, low quality, distorted, watermark, text")
        row = ctk.CTkFrame(left, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=5)
        self.size_var = ctk.StringVar(value="512 x 512")
        ctk.CTkOptionMenu(row, variable=self.size_var, values=["512 x 512", "512 x 768", "768 x 512"], fg_color="#20232a", button_color="#e0444e").pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.steps_var = ctk.StringVar(value="20")
        ctk.CTkOptionMenu(row, variable=self.steps_var, values=["15", "20", "25", "30"], fg_color="#20232a", button_color="#e0444e").pack(side="left", fill="x", expand=True, padx=4)
        self.seed_var = ctk.StringVar(value="-1")
        ctk.CTkEntry(row, textvariable=self.seed_var, placeholder_text="Seed (-1=random)", fg_color="#20232a").pack(side="left", fill="x", expand=True, padx=(4, 0))
        self.generate_button = ctk.CTkButton(left, text="Generate image", height=42, fg_color="#e0444e", hover_color="#bd3540", command=self.generate)
        self.generate_button.pack(fill="x", padx=14, pady=(12, 8))
        ctk.CTkButton(left, text="Install / repair Image Engine", height=36, fg_color="#30343d", command=self.install_engine).pack(fill="x", padx=14, pady=(0, 8))
        self.status_var = ctk.StringVar(value="Checking...")
        ctk.CTkLabel(left, textvariable=self.status_var, text_color="#9ca3af", wraplength=430, justify="left").pack(anchor="w", padx=14, pady=(0, 14))
        right = ctk.CTkFrame(body, fg_color="#17191e", corner_radius=12)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.grid_rowconfigure(0, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self.preview_label = ctk.CTkLabel(right, text="Your image will appear here", text_color="#9ca3af")
        self.preview_label.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        buttons = ctk.CTkFrame(right, fg_color="transparent")
        buttons.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))
        ctk.CTkButton(buttons, text="Open image", fg_color="#30343d", command=self.open_current).pack(side="left", fill="x", expand=True, padx=3)
        ctk.CTkButton(buttons, text="Open folder", fg_color="#30343d", command=self.open_folder).pack(side="left", fill="x", expand=True, padx=3)
        ctk.CTkLabel(right, text="GENERATION HISTORY", text_color="#e0444e", font=ctk.CTkFont(size=10, weight="bold")).grid(row=2, column=0, sticky="w", padx=14, pady=(3, 0))
        self.history = ctk.CTkScrollableFrame(right, height=125, fg_color="transparent")
        self.history.grid(row=3, column=0, sticky="ew", padx=8, pady=(0, 8))
        ctk.CTkLabel(body, text="Stable Diffusion 1.5 • Local model files are stored inside the OMNIX folder.", text_color="#8d929c", font=ctk.CTkFont(size=10)).grid(row=1, column=0, columnspan=2, sticky="w", pady=(9, 0))

    def refresh_status(self):
        def worker():
            self.events.put(("engine_status", engine_status()))
        threading.Thread(target=worker, daemon=True).start()

    def install_engine(self):
        script = Path(__file__).resolve().parents[1] / "setup_image_engine.bat"
        if not script.exists():
            messagebox.showerror("OMNIX", "setup_image_engine.bat was not found. Update OMNIX from GitHub first.", parent=self)
            return
        subprocess.Popen(["cmd.exe", "/c", "start", "OMNIX Image Engine Setup", str(script)], cwd=str(script.parent))

    def generate(self):
        if self.busy:
            return
        prompt = self.prompt.get("1.0", "end").strip()
        negative = self.negative.get("1.0", "end").strip()
        width, height = [int(value.strip()) for value in self.size_var.get().split("x")]
        try:
            seed = int(self.seed_var.get().strip())
            steps = int(self.steps_var.get())
        except ValueError:
            messagebox.showwarning("OMNIX", "Seed must be an integer. Use -1 for random.", parent=self)
            return
        self.busy = True
        self.generate_button.configure(state="disabled", text="Generating...")
        def worker():
            try:
                path = generate_image(prompt, negative, width, height, steps, seed=seed, status_callback=lambda value: self.events.put(("status", value)))
                self.events.put(("done", str(path)))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def refresh_history(self):
        for child in self.history.winfo_children():
            child.destroy()
        for path in list_generations()[:20]:
            ctk.CTkButton(self.history, text=path.name, anchor="w", height=28, fg_color="#20232a", command=lambda p=path: self.show_image(p)).pack(fill="x", padx=3, pady=2)

    def show_image(self, path):
        try:
            image = Image.open(path).convert("RGB")
            image.thumbnail((480, 520))
            self.preview = ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
            self.preview_label.configure(image=self.preview, text="")
            self.current_path = path
            meta = path.with_suffix(".json")
            if meta.exists():
                data = json.loads(meta.read_text(encoding="utf-8"))
                self.prompt.delete("1.0", "end")
                self.prompt.insert("1.0", data.get("prompt", ""))
                self.negative.delete("1.0", "end")
                self.negative.insert("1.0", data.get("negative_prompt", ""))
                self.seed_var.set(str(data.get("seed", -1)))
        except Exception as exc:
            messagebox.showerror("OMNIX", f"Could not open image: {exc}", parent=self)

    def open_current(self):
        if self.current_path and self.current_path.exists():
            os.startfile(str(self.current_path))

    def open_folder(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(OUTPUT_DIR))

    def _process_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "engine_status":
                    info = event[1]
                    if info.get("installed") and info.get("cuda"):
                        self.engine_label.configure(text=f"GPU READY • {info.get('gpu')}", text_color="#65c995")
                        self.status_var.set("Image Engine ready. Describe an image and press Generate.")
                    elif info.get("installed"):
                        self.engine_label.configure(text="CUDA NOT AVAILABLE", text_color="#e0a34e")
                        self.status_var.set("PyTorch is installed, but CUDA is unavailable. Check your NVIDIA driver and rerun setup.")
                    else:
                        self.engine_label.configure(text="ENGINE NOT INSTALLED", text_color="#e0a34e")
                        self.status_var.set("Click Install / repair Image Engine. It installs PyTorch and image-generation libraries.")
                elif event[0] == "status":
                    self.status_var.set(event[1])
                elif event[0] == "done":
                    self.busy = False
                    self.generate_button.configure(state="normal", text="Generate image")
                    self.show_image(Path(event[1]))
                    self.status_var.set(f"Saved: {event[1]}")
                    self.refresh_history()
                elif event[0] == "error":
                    self.busy = False
                    self.generate_button.configure(state="normal", text="Generate image")
                    self.status_var.set(event[1])
                    messagebox.showerror("OMNIX Image Studio", event[1], parent=self)
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(100, self._process_events)
