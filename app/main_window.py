import threading
import customtkinter as ctk
from tkinter import messagebox, simpledialog

from app.database import ChatDatabase
from core.ollama_client import OllamaClient, OllamaError


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class OmnixApp(ctk.CTk):
    BG = "#101114"
    PANEL = "#17191e"
    PANEL_2 = "#20232a"
    RED = "#e0444e"
    TEXT = "#f3f4f6"
    MUTED = "#9ca3af"

    def __init__(self):
        super().__init__()
        self.title("OMNIX AI")
        self.geometry("1120x760")
        self.minsize(820, 580)
        self.configure(fg_color=self.BG)

        self.db = ChatDatabase()
        self.client = OllamaClient()
        self.conversation_id = None
        self.busy = False
        self.cancel_event = None
        self.system_prompt = self.db.get_setting("system_prompt", "You are OMNIX, a helpful local AI assistant. Be accurate, clear, and honest.")
        self.temperature = float(self.db.get_setting("temperature", "0.7"))
        self.model_var = ctk.StringVar(value="Checking Ollama...")
        self.status_var = ctk.StringVar(value="Connecting to local AI")
        self._build_ui()
        self.new_chat()
        self.refresh_models()

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0, fg_color=self.PANEL)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(3, weight=1)

        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(22, 18))
        ctk.CTkLabel(
            brand, text="OMNIX", font=ctk.CTkFont(size=25, weight="bold"),
            text_color=self.TEXT
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand, text="LOCAL INTELLIGENCE", font=ctk.CTkFont(size=10, weight="bold"),
            text_color=self.RED
        ).pack(anchor="w", pady=(1, 0))

        ctk.CTkButton(
            self.sidebar, text="+  New chat", height=42, corner_radius=10,
            fg_color=self.RED, hover_color="#bd3540", text_color="white",
            command=self.new_chat
        ).pack(fill="x", padx=16, pady=(0, 7))
        ctk.CTkButton(
            self.sidebar, text="⚙  Settings", height=34, corner_radius=9,
            fg_color=self.PANEL_2, hover_color="#2b3039",
            command=self.open_settings
        ).pack(fill="x", padx=16, pady=(0, 15))

        ctk.CTkLabel(
            self.sidebar, text="YOUR CONVERSATIONS",
            font=ctk.CTkFont(size=10, weight="bold"), text_color=self.MUTED
        ).pack(anchor="w", padx=19, pady=(0, 8))

        self.history = ctk.CTkScrollableFrame(
            self.sidebar, fg_color="transparent", corner_radius=0
        )
        self.history.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        bottom = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom.pack(fill="x", padx=14, pady=14)
        ctk.CTkLabel(
            bottom, text="●  LOCAL MODE", text_color="#65c995",
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            bottom, text="Your chats stay on this PC",
            text_color=self.MUTED, font=ctk.CTkFont(size=10)
        ).pack(anchor="w", pady=(3, 0))

        main = ctk.CTkFrame(self, fg_color=self.BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_rowconfigure(1, weight=1)
        main.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(main, fg_color=self.PANEL, corner_radius=0, height=70)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header, text="AI ASSISTANT", text_color=self.MUTED,
            font=ctk.CTkFont(size=11, weight="bold")
        ).grid(row=0, column=0, sticky="w", padx=22, pady=(13, 0))
        ctk.CTkLabel(
            header, text="Chat with your local model",
            text_color=self.TEXT, font=ctk.CTkFont(size=15, weight="bold")
        ).grid(row=1, column=0, sticky="w", padx=22, pady=(1, 12))

        self.model_menu = ctk.CTkOptionMenu(
            header, variable=self.model_var, values=["Checking Ollama..."],
            width=190, height=34, fg_color=self.PANEL_2,
            button_color=self.RED, button_hover_color="#bd3540",
            command=lambda _: self.status_var.set("Model selected")
        )
        self.model_menu.grid(row=0, column=1, rowspan=2, padx=(8, 8), pady=16)
        ctk.CTkButton(
            header, text="↻", width=36, height=34, corner_radius=9,
            fg_color=self.PANEL_2, hover_color="#2b3039",
            command=self.refresh_models
        ).grid(row=0, column=2, rowspan=2, padx=(0, 6), pady=16)
        ctk.CTkButton(
            header, text="Models", width=70, height=34, corner_radius=9,
            fg_color=self.PANEL_2, hover_color="#2b3039",
            command=self.open_model_manager
        ).grid(row=0, column=3, rowspan=2, padx=(0, 16), pady=16)

        self.chat_area = ctk.CTkScrollableFrame(
            main, fg_color=self.BG, corner_radius=0
        )
        self.chat_area.grid(row=1, column=0, sticky="nsew", padx=16, pady=12)

        composer = ctk.CTkFrame(main, fg_color=self.PANEL, corner_radius=14)
        composer.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 10))
        composer.grid_columnconfigure(0, weight=1)
        self.prompt = ctk.CTkTextbox(
            composer, height=76, corner_radius=10, fg_color=self.PANEL_2,
            border_width=0, text_color=self.TEXT, wrap="word",
            font=ctk.CTkFont(size=13)
        )
        self.prompt.grid(row=0, column=0, sticky="ew", padx=(10, 6), pady=10)
        self.prompt.bind("<Return>", self._enter_to_send)
        self.prompt.bind("<Shift-Return>", lambda event: None)

        self.send_button = ctk.CTkButton(
            composer, text="Send  ➤", width=104, height=42,
            corner_radius=10, fg_color=self.RED, hover_color="#bd3540",
            command=self.send_message
        )
        self.send_button.grid(row=0, column=1, padx=(4, 6), pady=10)
        self.stop_button = ctk.CTkButton(
            composer, text="Stop", width=72, height=42, corner_radius=10,
            fg_color="#343840", hover_color="#4a505b", state="disabled",
            command=self.stop_generation
        )
        self.stop_button.grid(row=0, column=2, padx=(0, 10), pady=10)

        footer = ctk.CTkFrame(main, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 9))
        ctk.CTkLabel(
            footer, textvariable=self.status_var, text_color=self.MUTED,
            font=ctk.CTkFont(size=10)
        ).pack(side="left")
        ctk.CTkLabel(
            footer, text="Local inference • No cloud API",
            text_color=self.MUTED, font=ctk.CTkFont(size=10)
        ).pack(side="right")

        self._show_welcome()

    def _show_welcome(self):
        ctk.CTkLabel(
            self.chat_area, text="Welcome to OMNIX",
            font=ctk.CTkFont(size=27, weight="bold"), text_color=self.TEXT
        ).pack(pady=(90, 8))
        ctk.CTkLabel(
            self.chat_area,
            text="Your local AI workspace. Ask a question to get started.",
            font=ctk.CTkFont(size=13), text_color=self.MUTED
        ).pack()

    def _clear_chat_view(self):
        for widget in self.chat_area.winfo_children():
            widget.destroy()

    def _add_message(self, role: str, content: str):
        is_user = role == "user"
        frame = ctk.CTkFrame(
            self.chat_area,
            fg_color=self.PANEL_2 if is_user else self.PANEL,
            corner_radius=12
        )
        frame.pack(fill="x", padx=(100, 12) if is_user else (12, 100), pady=7)
        ctk.CTkLabel(
            frame, text="YOU" if is_user else "OMNIX",
            text_color=self.RED if is_user else "#75a9ff",
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=14, pady=(10, 2))
        body = ctk.CTkLabel(
            frame, text=content, justify="left", anchor="w",
            wraplength=650, text_color=self.TEXT,
            font=ctk.CTkFont(size=13)
        )
        body.pack(fill="x", padx=14, pady=(0, 12))
        self.chat_area.after(80, self.chat_area._parent_canvas.yview_moveto, 1)
        return body

    def _enter_to_send(self, event):
        if not (event.state & 0x0001):
            self.send_message()
            return "break"
        return None

    def new_chat(self):
        if self.busy:
            return
        self.conversation_id = self.db.create_conversation()
        self._clear_chat_view()
        self._show_welcome()
        self._refresh_history()
        self.status_var.set("New conversation")

    def _refresh_history(self):
        for widget in self.history.winfo_children():
            widget.destroy()
        for row in self.db.list_conversations():
            row_frame = ctk.CTkFrame(self.history, fg_color="transparent")
            row_frame.pack(fill="x", pady=2)
            button = ctk.CTkButton(
                row_frame, text=row["title"], anchor="w", height=35,
                corner_radius=8, fg_color="transparent",
                hover_color=self.PANEL_2, text_color=self.TEXT,
                command=lambda cid=row["id"]: self.open_conversation(cid)
            )
            button.pack(side="left", fill="x", expand=True)
            ctk.CTkButton(
                row_frame, text="⋯", width=30, height=35, corner_radius=8,
                fg_color="transparent", hover_color=self.PANEL_2,
                command=lambda cid=row["id"], title=row["title"]: self.manage_conversation(cid, title)
            ).pack(side="right")

    def manage_conversation(self, conversation_id: int, current_title: str):
        if self.busy:
            return
        action = messagebox.askyesnocancel(
            "Conversation",
            f"Rename this conversation?\n\nYes = rename\nNo = delete\nCancel = keep it"
        )
        if action is None:
            return
        if action:
            title = simpledialog.askstring("Rename conversation", "New conversation name:", initialvalue=current_title, parent=self)
            if title and title.strip():
                self.db.rename_conversation(conversation_id, title)
        else:
            if not messagebox.askyesno("Delete conversation", "Permanently delete this conversation and its messages?", parent=self):
                return
            self.db.delete_conversation(conversation_id)
            if self.conversation_id == conversation_id:
                self.new_chat()
                return
        self._refresh_history()

    def open_model_manager(self):
        window = ctk.CTkToplevel(self)
        window.title("OMNIX Model Manager")
        window.geometry("520x470")
        window.configure(fg_color=self.BG)
        window.transient(self)
        window.grab_set()

        ctk.CTkLabel(window, text="Model manager", font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=self.TEXT).pack(anchor="w", padx=22, pady=(20, 4))
        ctk.CTkLabel(window, text="Models installed in your local Ollama library",
                     text_color=self.MUTED).pack(anchor="w", padx=22, pady=(0, 12))
        model_list = ctk.CTkScrollableFrame(window, fg_color=self.PANEL, height=220)
        model_list.pack(fill="both", expand=True, padx=22, pady=(0, 12))

        def render_models(models):
            for child in model_list.winfo_children():
                child.destroy()
            if not models:
                ctk.CTkLabel(model_list, text="No models installed", text_color=self.MUTED).pack(pady=18)
            for name in models:
                line = ctk.CTkFrame(model_list, fg_color="transparent")
                line.pack(fill="x", padx=6, pady=4)
                ctk.CTkLabel(line, text=name, text_color=self.TEXT, anchor="w").pack(side="left", fill="x", expand=True)
                ctk.CTkButton(
                    line, text="Remove", width=72, height=28,
                    fg_color="#343840", hover_color="#8f3038",
                    command=lambda item=name: remove_model(item)
                ).pack(side="right")

        def load_models():
            def worker():
                try:
                    models = self.client.list_models()
                    self.after(0, lambda: render_models(models))
                except OllamaError as exc:
                    self.after(0, lambda: self.status_var.set(str(exc)))
            threading.Thread(target=worker, daemon=True).start()

        def remove_model(name):
            if not messagebox.askyesno("Remove model", f"Delete {name} from this PC?", parent=window):
                return
            self.status_var.set(f"Removing {name}...")
            def worker():
                try:
                    self.client.delete_model(name)
                    models = self.client.list_models()
                    self.after(0, lambda: (render_models(models), self._set_models(models), self.status_var.set(f"Removed {name}")))
                except OllamaError as exc:
                    self.after(0, lambda: self.status_var.set(str(exc)))
            threading.Thread(target=worker, daemon=True).start()

        download_row = ctk.CTkFrame(window, fg_color="transparent")
        download_row.pack(fill="x", padx=22, pady=(0, 8))
        model_entry = ctk.CTkEntry(download_row, placeholder_text="Model name, e.g. qwen3:4b")
        model_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        progress_label = ctk.CTkLabel(window, text="Download a model by its Ollama name", text_color=self.MUTED)
        progress_label.pack(anchor="w", padx=22, pady=(0, 6))

        def download_model():
            name = model_entry.get().strip()
            if not name or " " in name:
                messagebox.showwarning("OMNIX", "Enter a valid model name, for example qwen3:4b.", parent=window)
                return
            download_button.configure(state="disabled", text="Downloading...")
            progress_label.configure(text=f"Starting download: {name}")
            def worker():
                try:
                    for item in self.client.pull_model(name):
                        status = item.get("status", "Downloading")
                        total = item.get("total")
                        completed = item.get("completed")
                        if total and completed:
                            status = f"{status} — {int(completed * 100 / total)}%"
                        self.after(0, lambda value=status: progress_label.configure(text=value))
                    models = self.client.list_models()
                    self.after(0, lambda: (render_models(models), self._set_models(models),
                                           download_button.configure(state="normal", text="Download"),
                                           progress_label.configure(text=f"{name} is ready")))
                except OllamaError as exc:
                    self.after(0, lambda: (download_button.configure(state="normal", text="Download"),
                                           progress_label.configure(text=str(exc))))
            threading.Thread(target=worker, daemon=True).start()

        download_button = ctk.CTkButton(
            download_row, text="Download", width=100, height=34,
            fg_color=self.RED, hover_color="#bd3540", command=download_model
        )
        download_button.pack(side="right")
        load_models()
        ctk.CTkButton(window, text="Close", fg_color=self.PANEL_2,
                      hover_color="#2b3039", command=window.destroy).pack(fill="x", padx=22, pady=(0, 18))

    def open_settings(self):
        window = ctk.CTkToplevel(self)
        window.title("OMNIX Settings")
        window.geometry("560x510")
        window.resizable(False, False)
        window.configure(fg_color=self.BG)
        window.transient(self)
        window.grab_set()

        ctk.CTkLabel(window, text="Settings", font=ctk.CTkFont(size=23, weight="bold"),
                     text_color=self.TEXT).pack(anchor="w", padx=24, pady=(22, 4))
        ctk.CTkLabel(window, text="System instructions", text_color=self.MUTED).pack(anchor="w", padx=24, pady=(14, 6))
        prompt_box = ctk.CTkTextbox(window, height=210, wrap="word", fg_color=self.PANEL_2)
        prompt_box.pack(fill="x", padx=24)
        prompt_box.insert("1.0", self.system_prompt)

        temp_label = ctk.CTkLabel(window, text=f"Temperature: {self.temperature:.2f}", text_color=self.TEXT)
        temp_label.pack(anchor="w", padx=24, pady=(20, 4))
        temp_slider = ctk.CTkSlider(
            window, from_=0, to=2, number_of_steps=40,
            command=lambda value: temp_label.configure(text=f"Temperature: {value:.2f}")
        )
        temp_slider.set(self.temperature)
        temp_slider.pack(fill="x", padx=24)

        ctk.CTkLabel(
            window, text="Lower values are more predictable; higher values are more creative.",
            text_color=self.MUTED, font=ctk.CTkFont(size=11)
        ).pack(anchor="w", padx=24, pady=(5, 0))

        def save_settings():
            self.system_prompt = prompt_box.get("1.0", "end").strip()
            self.temperature = round(float(temp_slider.get()), 2)
            self.db.set_setting("system_prompt", self.system_prompt)
            self.db.set_setting("temperature", str(self.temperature))
            self.status_var.set("Settings saved")
            window.destroy()

        ctk.CTkButton(
            window, text="Save settings", height=40, fg_color=self.RED,
            hover_color="#bd3540", command=save_settings
        ).pack(fill="x", padx=24, pady=24)

    def stop_generation(self):
        if self.busy and self.cancel_event:
            self.cancel_event.set()
            self.status_var.set("Stopping generation...")

    def open_conversation(self, conversation_id: int):
        if self.busy:
            return
        self.conversation_id = conversation_id
        self._clear_chat_view()
        messages = self.db.get_messages(conversation_id)
        if not messages:
            self._show_welcome()
        for message in messages:
            self._add_message(message["role"], message["content"])
        self.status_var.set("Conversation loaded")

    def refresh_models(self):
        def worker():
            try:
                models = self.client.list_models()
                self.after(0, lambda: self._set_models(models))
            except OllamaError as exc:
                self.after(0, lambda: self._models_failed(str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _set_models(self, models):
        if not models:
            self.model_var.set("No models installed")
            self.model_menu.configure(values=["No models installed"])
            self.status_var.set("Run: ollama pull qwen3:4b")
            return
        current = self.model_var.get()
        self.model_menu.configure(values=models)
        self.model_var.set(current if current in models else models[0])
        self.status_var.set(f"{len(models)} local model(s) available")

    def _models_failed(self, error):
        self.model_var.set("Ollama unavailable")
        self.model_menu.configure(values=["Ollama unavailable"])
        self.status_var.set("Ollama is not running")
        self.after(400, lambda: None)

    def send_message(self):
        if self.busy:
            return
        prompt = self.prompt.get("1.0", "end").strip()
        if not prompt:
            return
        model = self.model_var.get()
        if model in ("Ollama unavailable", "No models installed", "Checking Ollama..."):
            messagebox.showwarning(
                "OMNIX", "No model is ready. Start Ollama and run: ollama pull qwen3:4b"
            )
            return

        self.prompt.delete("1.0", "end")
        self.db.add_message(self.conversation_id, "user", prompt)
        self._add_message("user", prompt)
        self._refresh_history()
        answer_widget = self._add_message("assistant", "")
        self.busy = True
        self.send_button.configure(state="disabled", text="Thinking...")
        self.status_var.set(f"Generating with {model}...")
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(
            {"role": item["role"], "content": item["content"]}
            for item in self.db.get_messages(self.conversation_id)
        )
        self.cancel_event = threading.Event()
        self.stop_button.configure(state="normal")
        threading.Thread(
            target=self._generate,
            args=(model, messages, answer_widget, self.temperature, self.cancel_event),
            daemon=True
        ).start()

    def _generate(self, model, messages, answer_widget, temperature, cancel_event):
        chunks = []
        try:
            for chunk in self.client.stream_chat(model, messages, temperature, cancel_event):
                chunks.append(chunk)
                text = "".join(chunks)
                self.after(0, lambda value=text: self._update_answer(answer_widget, value))
            answer = "".join(chunks).strip()
            if cancel_event.is_set():
                self.after(0, lambda value=answer: self._finish_generation(value, answer_widget, cancelled=True))
                return
            self.after(
                0,
                lambda value=answer: self._finish_generation(
                    value or "The model returned an empty response.",
                    answer_widget,
                    failed=not bool(value),
                ),
            )
        except OllamaError as exc:
            error = f"OMNIX error: {exc}"
            self.after(
                0,
                lambda value=error: self._finish_generation(value, answer_widget, failed=True),
            )
        except Exception as exc:
            error = f"Unexpected error: {exc}"
            self.after(
                0,
                lambda value=error: self._finish_generation(value, answer_widget, failed=True),
            )

    def _update_answer(self, widget, text):
        if widget.winfo_exists():
            widget.configure(text=text)

    def _finish_generation(self, message, answer_widget, failed=False, cancelled=False):
        if answer_widget.winfo_exists():
            answer_widget.configure(text=message)
        if failed:
            self.status_var.set("Generation failed")
        else:
            if message:
                self.db.add_message(self.conversation_id, "assistant", message)
            self.status_var.set("Generation stopped" if cancelled else "Response complete")
        self.busy = False
        self.cancel_event = None
        self.send_button.configure(state="normal", text="Send  ➤")
        self.stop_button.configure(state="disabled")
        self._refresh_history()

    def on_close(self):
        self.db.close()
        self.destroy()
