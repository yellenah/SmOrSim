"""LLM Teaching Assistant chat panel for SmOrSim."""

from typing import List, Dict, Optional

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPlainTextEdit, QPushButton, QComboBox,
    QCheckBox, QLabel, QFrame, QSizePolicy,
    QScrollArea,
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from cpu.core import CPU
from gui.llm_config import LLMConfig
from gui.llm_context import LLMContextGatherer
from gui.llm_worker import LLMWorker


class LLMPanel(QWidget):
    """Separate window for the LLM teaching assistant chat."""

    _BUBBLE_MAX_WIDTH = 380

    def __init__(self, cpu: CPU, parent=None):
        super().__init__(parent, Qt.Window)
        self.setWindowTitle("SmOrSim — AI Teaching Assistant")
        self.setMinimumSize(480, 600)
        self.resize(520, 700)

        self._cpu = cpu
        self._config = LLMConfig()
        self._context = LLMContextGatherer(cpu)
        self._worker = LLMWorker(self._config, self)
        self._messages: List[Dict[str, str]] = []
        self._streaming = False
        self._current_response = ""
        self._current_bubble: Optional[QLabel] = None

        self._build_ui()
        self._connect_signals()

        QTimer.singleShot(500, self._refresh_models)

    def _build_ui(self) -> None:
        self._chat_font = QFont(self.font())
        self._chat_font.setPointSize(12)

        self.setStyleSheet(
            "QWidget#LLMPanel { background-color: #fafafa; }"
            "QScrollArea { background-color: #f0f0f0; border: none; }"
            "QPlainTextEdit {"
            "  background-color: white; color: #333;"
            "  border: 1px solid #ddd; border-radius: 8px; padding: 8px;"
            "}"
            "QFrame#input_frame {"
            "  background-color: white; border: 1px solid #ddd;"
            "  border-radius: 10px;"
            "}"
        )
        self.setObjectName("LLMPanel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.addWidget(QLabel("Model:"))
        self._model_combo = QComboBox()
        self._model_combo.setEditable(True)
        self._model_combo.addItem(self._config.model)
        self._model_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        header.addWidget(self._model_combo)

        self._status_label = QLabel("●")
        self._status_label.setStyleSheet("color: gray;")
        self._status_label.setToolTip("Checking connection...")
        header.addWidget(self._status_label)
        layout.addLayout(header)

        options = QHBoxLayout()
        self._include_program_cb = QCheckBox("Include program")
        self._include_program_cb.setChecked(True)
        self._include_cpu_state_cb = QCheckBox("Include CPU state")
        self._include_cpu_state_cb.setChecked(True)
        options.addWidget(self._include_program_cb)
        options.addWidget(self._include_cpu_state_cb)
        options.addStretch()
        layout.addLayout(options)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet("color: #e0e0e0;")
        layout.addWidget(separator)

        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll_area.setFrameShape(QFrame.NoFrame)

        self._messages_container = QWidget()
        self._messages_layout = QVBoxLayout(self._messages_container)
        self._messages_layout.setContentsMargins(4, 8, 4, 8)
        self._messages_layout.setSpacing(6)
        self._messages_layout.addStretch()

        self._empty_hint = QLabel("Ask a question about your program to get started.")
        self._empty_hint.setAlignment(Qt.AlignCenter)
        self._empty_hint.setFont(self._chat_font)
        self._empty_hint.setStyleSheet("color: #999; padding: 24px;")
        self._messages_layout.insertWidget(0, self._empty_hint)

        self._scroll_area.setWidget(self._messages_container)
        layout.addWidget(self._scroll_area, stretch=1)

        quick_actions = QHBoxLayout()
        self._explain_btn = QPushButton("Explain")
        self._explain_btn.setToolTip("Ask the LLM to explain the current program")
        self._whats_wrong_btn = QPushButton("What's wrong?")
        self._whats_wrong_btn.setToolTip("Ask about the last error or unexpected behavior")
        self._help_btn = QPushButton("Help me write...")
        self._help_btn.setToolTip("Get step-by-step guidance for writing a program")
        quick_actions.addWidget(self._explain_btn)
        quick_actions.addWidget(self._whats_wrong_btn)
        quick_actions.addWidget(self._help_btn)
        layout.addLayout(quick_actions)

        input_frame = QFrame()
        input_frame.setObjectName("input_frame")
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(8, 8, 8, 8)
        input_layout.setSpacing(8)

        self._input_field = QPlainTextEdit()
        self._input_field.setMaximumHeight(72)
        self._input_field.setPlaceholderText("Type a message...")
        self._input_field.setFont(self._chat_font)
        self._input_field.setFrameShape(QFrame.NoFrame)
        input_layout.addWidget(self._input_field)

        btn_col = QVBoxLayout()
        btn_col.setSpacing(4)
        self._send_btn = QPushButton("Send")
        self._send_btn.setDefault(True)
        self._stop_btn = QPushButton("Stop")
        self._stop_btn.setVisible(False)
        btn_col.addWidget(self._send_btn)
        btn_col.addWidget(self._stop_btn)
        input_layout.addLayout(btn_col)
        layout.addWidget(input_frame)

        self._clear_btn = QPushButton("Clear Chat")
        self._clear_btn.setFlat(True)
        layout.addWidget(self._clear_btn, alignment=Qt.AlignRight)

    def _connect_signals(self) -> None:
        self._send_btn.clicked.connect(self._on_send)
        self._stop_btn.clicked.connect(self._on_stop)
        self._clear_btn.clicked.connect(self._on_clear)
        self._explain_btn.clicked.connect(lambda: self._quick_action("Explain what my current program does, step by step."))
        self._whats_wrong_btn.clicked.connect(lambda: self._quick_action("What's wrong with my program? Why isn't it working as expected?"))
        self._help_btn.clicked.connect(lambda: self._quick_action("Help me write a program. What should I start with?"))
        self._model_combo.currentTextChanged.connect(self._on_model_changed)
        self._worker.token_received.connect(self._on_token)
        self._worker.response_done.connect(self._on_response_done)
        self._worker.error_occurred.connect(self._on_error)
        self._worker.models_loaded.connect(self._on_models_loaded)

    def set_program_source(self, source: str) -> None:
        """Update the program source available for context."""
        self._context.set_program_source(source)

    def set_last_error(self, error: Optional[str]) -> None:
        """Store the last assembler error for context."""
        self._context.set_last_error(error)

    def _on_send(self) -> None:
        text = self._input_field.toPlainText().strip()
        if not text or self._streaming:
            return
        self._input_field.clear()
        self._send_message(text)

    def _quick_action(self, prompt: str) -> None:
        if self._streaming:
            return
        self._send_message(prompt)

    def _send_message(self, user_text: str) -> None:
        context = self._context.build_context(
            include_program=self._include_program_cb.isChecked(),
            include_cpu_state=self._include_cpu_state_cb.isChecked(),
        )

        display_text = user_text
        full_text = user_text
        if context:
            full_text = f"{user_text}\n\n{context}"

        self._append_user_message(display_text)

        system_prompt = self._config.load_system_prompt()
        api_messages = [{"role": "system", "content": system_prompt}]
        for msg in self._messages:
            api_messages.append(msg)
        api_messages.append({"role": "user", "content": full_text})

        self._messages.append({"role": "user", "content": full_text})

        self._streaming = True
        self._current_response = ""
        self._send_btn.setVisible(False)
        self._stop_btn.setVisible(True)
        self._append_assistant_start()

        self._worker.send_message(api_messages)

    def _on_token(self, token: str) -> None:
        self._current_response += token
        if self._current_bubble is not None:
            self._current_bubble.setText(self._current_response)
            self._scroll_to_bottom()

    def _on_response_done(self, full_response: str) -> None:
        self._messages.append({"role": "assistant", "content": full_response})
        self._streaming = False
        self._current_bubble = None
        self._send_btn.setVisible(True)
        self._stop_btn.setVisible(False)
        self._update_status("green", "Connected")

    def _on_error(self, error_msg: str) -> None:
        self._streaming = False
        self._current_bubble = None
        self._send_btn.setVisible(True)
        self._stop_btn.setVisible(False)
        self._append_error(error_msg)
        self._update_status("red", error_msg.split("\n")[0])

    def _on_stop(self) -> None:
        self._worker.cancel()

    def _on_clear(self) -> None:
        self._messages.clear()
        self._current_response = ""
        self._current_bubble = None
        while self._messages_layout.count() > 1:
            item = self._messages_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._empty_hint = QLabel("Ask a question about your program to get started.")
        self._empty_hint.setAlignment(Qt.AlignCenter)
        self._empty_hint.setFont(self._chat_font)
        self._empty_hint.setStyleSheet("color: #999; padding: 24px;")
        self._messages_layout.insertWidget(0, self._empty_hint)

    def _on_model_changed(self, model_name: str) -> None:
        self._config.model = model_name

    def _on_models_loaded(self, models: list) -> None:
        if models:
            current = self._model_combo.currentText()
            self._model_combo.clear()
            self._model_combo.addItems(models)
            if current in models:
                self._model_combo.setCurrentText(current)
            elif self._config.model in models:
                self._model_combo.setCurrentText(self._config.model)
            self._update_status("green", "Connected")
        else:
            self._update_status("red", "Ollama not detected")

    def _refresh_models(self) -> None:
        self._worker.fetch_models()

    def _hide_empty_hint(self) -> None:
        if self._empty_hint is not None:
            self._empty_hint.hide()

    def _create_bubble(self, text: str, role: str) -> QLabel:
        bubble = QLabel(text)
        bubble.setWordWrap(True)
        bubble.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bubble.setFont(self._chat_font)
        bubble.setMaximumWidth(self._BUBBLE_MAX_WIDTH)

        if role == "user":
            bubble.setStyleSheet(
                "QLabel {"
                "  background-color: #F76199; color: white;"
                "  border-radius: 14px; padding: 10px 14px;"
                "}"
            )
        elif role == "assistant":
            bubble.setStyleSheet(
                "QLabel {"
                "  background-color: white; color: #333;"
                "  border: 1px solid #e0e0e0; border-radius: 14px;"
                "  padding: 10px 14px;"
                "}"
            )
        else:
            bubble.setStyleSheet(
                "QLabel {"
                "  background-color: #fff0f0; color: #c0392b;"
                "  border: 1px solid #f5c6c6; border-radius: 14px;"
                "  padding: 10px 14px;"
                "}"
            )
        return bubble

    def _add_bubble_row(self, bubble: QLabel, role: str) -> None:
        self._hide_empty_hint()

        row_widget = QWidget()
        row = QHBoxLayout(row_widget)
        row.setContentsMargins(8, 2, 8, 2)

        if role == "user":
            row.addStretch(1)
            row.addWidget(bubble)
        else:
            row.addWidget(bubble)
            row.addStretch(1)

        insert_at = self._messages_layout.count() - 1
        self._messages_layout.insertWidget(insert_at, row_widget)
        self._scroll_to_bottom()

    def _append_user_message(self, text: str) -> None:
        self._add_bubble_row(self._create_bubble(text, "user"), "user")

    def _append_assistant_start(self) -> None:
        self._current_bubble = self._create_bubble("", "assistant")
        self._add_bubble_row(self._current_bubble, "assistant")

    def _append_error(self, text: str) -> None:
        self._add_bubble_row(self._create_bubble(f"⚠ {text}", "error"), "error")

    def _scroll_to_bottom(self) -> None:
        QTimer.singleShot(0, self._do_scroll_to_bottom)

    def _do_scroll_to_bottom(self) -> None:
        bar = self._scroll_area.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _update_status(self, color: str, tooltip: str) -> None:
        self._status_label.setStyleSheet(f"color: {color};")
        self._status_label.setToolTip(tooltip)
        self._status_label.setText("●")
