"""Background worker thread for streaming LLM responses via Ollama."""

import json
from typing import List, Dict

from PyQt5.QtCore import QThread, pyqtSignal

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

from gui.llm_config import LLMConfig


class LLMWorker(QThread):
    """Streams responses from a local Ollama model in a background thread."""

    token_received = pyqtSignal(str)
    response_done = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    models_loaded = pyqtSignal(list)

    def __init__(self, config: LLMConfig, parent=None):
        super().__init__(parent)
        self._config = config
        self._messages: List[Dict[str, str]] = []
        self._cancelled = False
        self._task = "chat"

    @property
    def config(self) -> LLMConfig:
        return self._config

    def send_message(self, messages: List[Dict[str, str]]) -> None:
        """Queue a chat request and start the thread."""
        self._messages = messages
        self._cancelled = False
        self._task = "chat"
        self.start()

    def fetch_models(self) -> None:
        """Fetch available models from Ollama (runs in thread)."""
        self._task = "list_models"
        self._cancelled = False
        self.start()

    def cancel(self) -> None:
        """Signal the worker to stop streaming."""
        self._cancelled = True

    def run(self) -> None:
        if self._task == "list_models":
            self._run_list_models()
        else:
            self._run_chat()

    def _run_chat(self) -> None:
        if not OLLAMA_AVAILABLE:
            self.error_occurred.emit(
                "The 'ollama' Python package is not installed.\n"
                "Install it with: pip install ollama"
            )
            return

        try:
            client = ollama.Client(host=self._config.endpoint)
            full_response = []

            stream = client.chat(
                model=self._config.model,
                messages=self._messages,
                stream=True,
                options={"temperature": self._config.temperature},
            )

            for chunk in stream:
                if self._cancelled:
                    break
                content = chunk.get("message", {}).get("content", "")
                if content:
                    full_response.append(content)
                    self.token_received.emit(content)

            self.response_done.emit("".join(full_response))

        except Exception as e:
            error_msg = str(e)
            if "connection" in error_msg.lower() or "refused" in error_msg.lower():
                self.error_occurred.emit(
                    "Cannot connect to Ollama.\n"
                    "Make sure Ollama is running (ollama serve) and accessible at:\n"
                    f"{self._config.endpoint}"
                )
            elif "not found" in error_msg.lower() or "pull" in error_msg.lower():
                self.error_occurred.emit(
                    f"Model '{self._config.model}' not found.\n"
                    f"Pull it with: ollama pull {self._config.model}\n"
                    "Or select a different model from the dropdown."
                )
            else:
                self.error_occurred.emit(f"LLM Error: {error_msg}")

    def _run_list_models(self) -> None:
        if not OLLAMA_AVAILABLE:
            self.models_loaded.emit([])
            return

        try:
            client = ollama.Client(host=self._config.endpoint)
            response = client.list()
            model_names = [m.get("name", m.get("model", "")) for m in response.get("models", [])]
            self.models_loaded.emit(model_names)
        except Exception:
            self.models_loaded.emit([])
