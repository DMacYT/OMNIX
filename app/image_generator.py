import os
import queue
import threading
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

try:
    from PIL import Image
except ImportError:
    Image = None

from core.comfyui_client import ComfyUIClient


class ImageGeneratorWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.client = ComfyUIClient()
        self.events = queue.Queue()
        self.busy = False
        self.preview_image = None
        self.title("OMNIX Image Studio")
        self.geometry("980x740")
        self.minsize(760, 600)
        self.configure(fg_color="#101114")
        self.transient(parent)
        self._build_ui()
        self.after(100, self._process_events)
        self.refresh_checkpoints()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(self, fg_color="#17191e", corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(header, text="OMNIX IMAGE STUDIO", font=ctk.CTkFont(size=20, weight="bold"), text_color="#f3f4f6").pack(side="left", padx=20, pady=16)
        ctk.CTkLabel(header, text="LOCAL IMAGE GENERATION • COMFYUI", text_color="#e0444e", font=ctk.CTkFont(size=10, weight="bold")).pack(side="left")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=16)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        controls = ctk.CTkFrame(body, fg_color="#17191e", corner_radius=12)
        controls.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(controls, text="Describe your image", text_color="#f3f4f6", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=14, pady=(14, 6))
        self.prompt = ctk.CTkTextbox(controls, height=145, fg_color="#20232a", wrap="word")
        self.prompt.pack(fill="x", padx=14, pady=(0, 10))
        self.prompt.insert("1.0", "A cinematic landscape at sunset, highly detailed, realistic lighting")
        ctk.CTkLabel(controls, text="Negative prompt", text_color="#9ca3af").pack(anchor="w", padx=14)
        self.negative = ctk.CTkTextbox(controls, height=70, fg_color="#20232a", wrap="word")
        self.negative.pack(fill="x", padx=14, pady=(5, 10))
        self.negative.insert("1.0", "blurry, low quality, distorted, watermark")
        ctk.CTkLabel(controls, text="ComfyUI checkpoint", text_color="#9ca3af").pack(anchor="w", padx=14)
        row = ctk.CTkFrame(controls, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(5, 10))
        self.checkpoint_var = ctk.StringVar(value="Checking ComfyUI...")
        self.checkpoint_menu = ctk.CTkOptionMenu(row, variable=self.checkpoint_var, values=["Checking ComfyUI..."], fg_color="#20232a", button_color="#e0444e")
        self.checkpoint_menu.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text="↻", width=38, command=self.refresh_checkpoints, fg_color="#20232a").pack(side="left", padx=(6, 0))
        settings = ctk.CTkFrame(controls, fg_color="transparent")
        settings.pack(fill="x", padx=14, pady=(2, 8))
        self.size_var = ctk.StringVar(value="768 x 768")
        ctk.CTkOptionMenu(settings, variable=self.size_var, values=["512 x 512", "768 x 768", "1024 x 1024", "768 x 1024", "1024 x 768"], fg_color="#20232a", button_color="#e0444e").pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.steps_var = ctk.StringVar(value="24")
        ctk.CTkOptionMenu(settings, variable=self.steps_var, values=["16", "20", "24", "28", "32"], fg_color="#20232a", button_color="#e0444e").pack(side="left", fill="x", expand=True, padx=(5, 0))
        self.generate_button = ctk.CTkButton(controls, text="Generate image", height=42, fg_color="#e0444e", hover_color="#bd3540", command=self.generate)
        self.generate_button.pack(fill="x", padx=14, pady=(8, 8))
        self.status_var = ctk.StringVar(value="Connect ComfyUI to begin.")
        ctk.CTkLabel(controls, textvariable=self.status_var, text_color="#9ca3af", wraplength=360, justify="left").pack(anchor="w", padx=14, pady=(0, 14))
        preview = ctk.CTkFrame(body, fg_color="#17191e", corner_radius=12)
        preview.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        preview.grid_rowconfigure(0, weight=1)
        preview.grid_columnconfigure(0, weight=1)
        self.preview_label = ctk.CTkLabel(preview, text="Your generated image will appear here", text_color="#9ca3af", wraplength=350)
        self.preview_label.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        ctk.CTkButton(preview, text="Open image folder", fg_color="#20232a", command=self.open_output_folder).grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
        ctk.CTkLabel(body, text="Requires ComfyUI running locally with a compatible checkpoint installed.", text_color="#9ca3af", font=ctk.CTkFont(size=10)).grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def refresh_checkpoints(self):
        self.status_var.set("Checking ComfyUI...")
        def worker():
            try:
                self.events.put(("checkpoints", self.client.get_checkpoints()))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def generate(self):
        if self.busy:
            return
        prompt = self.prompt.get("1.0", "end").strip()
        checkpoint = self.checkpoint_var.get()
        if not prompt:
            messagebox.showwarning("OMNIX", "Enter an image description.", parent=self)
            return
        if checkpoint in ("Checking ComfyUI...", "ComfyUI unavailable", "No checkpoints found"):
            messagebox.showwarning("OMNIX", "No checkpoint found. Install an image model in ComfyUI first.", parent=self)
            return
        width, height = [int(value.strip()) for value in self.size_var.get().split("x")]
        steps = int(self.steps_var.get())
        output_dir = Path.home() / "Pictures" / "OMNIX"
        negative = self.negative.get("1.0", "end").strip()
        self.busy = True
        self.generate_button.configure(state="disabled", text="Generating...")
        self.status_var.set("Sending prompt to ComfyUI...")
        def worker():
            try:
                path = self.client.generate(prompt, negative, checkpoint, width, height, steps, output_dir, lambda value: self.events.put(("status", value)))
                self.events.put(("done", str(path)))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _process_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "checkpoints":
                    values = event[1]
                    if values:
                        self.checkpoint_menu.configure(values=values)
                        self.checkpoint_var.set(values[0])
                        self.status_var.set(f"Ready • {len(values)} checkpoint(s) found")
                    else:
                        self.checkpoint_menu.configure(values=["No checkpoints found"])
                        self.checkpoint_var.set("No checkpoints found")
                        self.status_var.set("No checkpoint installed in ComfyUI.")
                elif event[0] == "status":
                    self.status_var.set(event[1])
                elif event[0] == "done":
                    self.busy = False
                    self.generate_button.configure(state="normal", text="Generate image")
                    path = Path(event[1])
                    self.status_var.set(f"Image saved: {path}")
                    if Image:
                        image = Image.open(path)
                        image.thumbnail((440, 520))
                        self.preview_image = ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
                        self.preview_label.configure(image=self.preview_image, text="")
                    else:
                        self.preview_label.configure(text=f"Saved to:\\n{path}")
                elif event[0] == "error":
                    self.busy = False
                    self.generate_button.configure(state="normal", text="Generate image")
                    self.status_var.set(event[1])
                    messagebox.showerror("OMNIX Image Studio", event[1], parent=self)
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(100, self._process_events)

    def open_output_folder(self):
        folder = Path.home() / "Pictures" / "OMNIX"
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(str(folder))