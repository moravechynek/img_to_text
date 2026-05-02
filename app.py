import sys
import tempfile
from pathlib import Path
from dotenv import load_dotenv
import os

from PIL import Image
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
import pytesseract

load_dotenv()

SUPPORTED_EXTENSIONS = {".bmp", ".gif", ".jfif", ".jpe", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
WINDOWS_TESSERACT_PATH = os.getenv('WIN_TESSERACT_PATH')


if sys.platform.startswith("win") and WINDOWS_TESSERACT_PATH != '':
    pytesseract.pytesseract.tesseract_cmd = str(WINDOWS_TESSERACT_PATH)


class OcrWorker(QThread):
    finished = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, image_path: Path):
        super().__init__()
        self.image_path = image_path

    def run(self):
        try:
            with Image.open(self.image_path) as image:
                text = pytesseract.image_to_string(image)
            self.finished.emit(text.strip())
        except pytesseract.TesseractNotFoundError:
            self.failed.emit(
                "Tesseract was not found. Install Tesseract OCR and make sure the tesseract command is in PATH."
            )
        except Exception as exc:
            self.failed.emit(f"OCR failed: {exc}")


class DropArea(QFrame):
    image_selected = pyqtSignal(Path)
    paste_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setObjectName("dropArea")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.title = QLabel("Image to Text")
        self.title.setObjectName("dropTitle")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.drop_hint = QLabel("Drop an image here")
        self.drop_hint.setObjectName("dropHint")
        self.drop_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.paste_hint = QLabel("or press Ctrl+V to paste an image from clipboard")
        self.paste_hint.setObjectName("pasteHint")
        self.paste_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.preview = QLabel()
        self.preview.setObjectName("preview")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(180)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(12)
        layout.addStretch()
        layout.addWidget(self.title)
        layout.addWidget(self.drop_hint)
        layout.addWidget(self.paste_hint)
        layout.addWidget(self.preview)
        layout.addStretch()

    def dragEnterEvent(self, event):
        if self._has_supported_image(event.mimeData()):
            event.acceptProposedAction()
            self._set_dragging(True)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_dragging(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self._set_dragging(False)
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                self.image_selected.emit(path)
                event.acceptProposedAction()
                return
        event.ignore()

    def keyPressEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_V:
            self.paste_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def set_image(self, path: Path):
        pixmap = QPixmap(str(path))
        self.drop_hint.setText(path.name)
        if pixmap.isNull():
            self.preview.setText(path.name)
            return
        scaled = pixmap.scaled(390, 230, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.preview.setPixmap(scaled)

    def reset(self):
        self.drop_hint.setText("Drop an image here")
        self.preview.clear()

    def _set_dragging(self, dragging: bool):
        self.setProperty("dragging", dragging)
        self.style().unpolish(self)
        self.style().polish(self)

    @staticmethod
    def _has_supported_image(mime_data):
        return any(Path(url.toLocalFile()).suffix.lower() in SUPPORTED_EXTENSIONS for url in mime_data.urls())


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Image to Text OCR")
        self.resize(980, 660)
        self.current_image_path = None
        self.worker = None

        self.drop_area = DropArea()
        self.drop_area.image_selected.connect(self.load_image)
        self.drop_area.paste_requested.connect(self.paste_from_clipboard)
        self.paste_shortcut = QShortcut(QKeySequence.StandardKey.Paste, self)
        self.paste_shortcut.activated.connect(self.paste_from_clipboard)

        self.select_button = QPushButton("Browse")
        self.select_button.clicked.connect(self.select_file)

        self.clear_button = QPushButton("Clear All")
        self.clear_button.clicked.connect(self.clear)

        self.convert_button = QPushButton("Convert")
        self.convert_button.setObjectName("primaryButton")
        self.convert_button.clicked.connect(self.convert_image)
        self.convert_button.setEnabled(False)

        controls = QHBoxLayout()
        controls.setSpacing(10)
        controls.addWidget(self.select_button)
        controls.addStretch()
        controls.addWidget(self.clear_button)
        controls.addWidget(self.convert_button)

        self.status_label = QLabel("Supported formats: JPG, PNG, GIF, BMP, TIFF, WEBP")
        self.status_label.setObjectName("statusLabel")

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()

        self.result = QPlainTextEdit()
        self.result.setPlaceholderText("Extracted text will appear here.")
        self.result.setObjectName("resultBox")

        self.copy_button = QPushButton("Copy Text")
        self.copy_button.clicked.connect(self.copy_text)

        self.save_button = QPushButton("Save .txt")
        self.save_button.clicked.connect(self.save_text)

        result_actions = QHBoxLayout()
        result_actions.addStretch()
        result_actions.addWidget(self.copy_button)
        result_actions.addWidget(self.save_button)

        left = QVBoxLayout()
        left.addWidget(self.drop_area, 1)
        left.addLayout(controls)
        left.addWidget(self.status_label)
        left.addWidget(self.progress)

        right_title = QLabel("Result")
        right_title.setObjectName("sectionTitle")

        right = QVBoxLayout()
        right.addWidget(right_title)
        right.addWidget(self.result, 1)
        right.addLayout(result_actions)

        root_layout = QHBoxLayout()
        root_layout.setContentsMargins(18, 18, 18, 18)
        root_layout.setSpacing(18)
        root_layout.addLayout(left, 1)
        root_layout.addLayout(right, 1)

        root = QWidget()
        root.setLayout(root_layout)
        self.setCentralWidget(root)
        self.setStyleSheet(STYLESHEET)

    def select_file(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "Select image",
            str(Path.home()),
            "Images (*.bmp *.gif *.jfif *.jpe *.jpeg *.jpg *.png *.tif *.tiff *.webp)",
        )
        if file_name:
            self.load_image(Path(file_name))

    def paste_from_clipboard(self):
        clipboard = QApplication.clipboard()
        mime_data = clipboard.mimeData()

        if mime_data.hasImage():
            image = clipboard.image()
            temp_path = Path(tempfile.gettempdir()) / "image_to_text_clipboard.png"
            if image.save(str(temp_path), "PNG"):
                self.load_image(temp_path)
                return

        if mime_data.hasUrls():
            for url in mime_data.urls():
                path = Path(url.toLocalFile())
                if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                    self.load_image(path)
                    return

        self.show_error("Clipboard does not contain a supported image.")

    def load_image(self, path: Path):
        if not path.exists() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            self.show_error("Please choose a supported image file.")
            return
        self.current_image_path = path
        self.drop_area.set_image(path)
        self.convert_button.setEnabled(True)
        self.status_label.setText(f"Ready: {path.name}")
        self.drop_area.setFocus()

    def convert_image(self):
        if not self.current_image_path:
            self.show_error("Select, drop, or paste an image first.")
            return
        self.set_busy(True)
        self.result.clear()
        self.status_label.setText("Running OCR...")
        self.worker = OcrWorker(self.current_image_path)
        self.worker.finished.connect(self.ocr_finished)
        self.worker.failed.connect(self.ocr_failed)
        self.worker.start()

    def ocr_finished(self, text: str):
        self.set_busy(False)
        self.result.setPlainText(text or "No text was detected.")
        self.status_label.setText("OCR complete")

    def ocr_failed(self, message: str):
        self.set_busy(False)
        self.show_error(message)
        self.status_label.setText("OCR failed")

    def set_busy(self, busy: bool):
        self.progress.setVisible(busy)
        self.convert_button.setEnabled(not busy and self.current_image_path is not None)
        self.select_button.setEnabled(not busy)
        self.clear_button.setEnabled(not busy)

    def copy_text(self):
        text = self.result.toPlainText()
        if not text:
            self.show_error("There is no text to copy.")
            return
        QApplication.clipboard().setText(text)
        self.status_label.setText("Text copied to clipboard")

    def save_text(self):
        text = self.result.toPlainText()
        if not text:
            self.show_error("There is no text to save.")
            return
        file_name, _ = QFileDialog.getSaveFileName(self, "Save text", "ocr-result.txt", "Text files (*.txt)")
        if file_name:
            Path(file_name).write_text(text, encoding="utf-8")
            self.status_label.setText(f"Saved: {Path(file_name).name}")

    def clear(self):
        self.current_image_path = None
        self.drop_area.reset()
        self.result.clear()
        self.convert_button.setEnabled(False)
        self.status_label.setText("Supported formats: JPG, PNG, GIF, BMP, TIFF, WEBP")

    def show_error(self, message: str):
        QMessageBox.warning(self, "Image to Text OCR", message)


STYLESHEET = """
QWidget {
    background: #f5f7fb;
    color: #172033;
    font-family: Segoe UI, Arial, sans-serif;
    font-size: 14px;
}
#dropArea {
    background: #ffffff;
    border: 2px dashed #8aa0bd;
    border-radius: 8px;
}
#dropArea[dragging="true"] {
    border-color: #2674d9;
    background: #eef6ff;
}
#dropTitle {
    font-size: 28px;
    font-weight: 700;
    color: #15233a;
}
#dropHint {
    font-size: 18px;
    font-weight: 600;
    color: #32445d;
}
#pasteHint, #statusLabel {
    color: #65758c;
}
#preview {
    background: #f8fafc;
    border: 1px solid #e1e7ef;
    border-radius: 6px;
}
#sectionTitle {
    font-size: 20px;
    font-weight: 700;
}
#resultBox {
    background: #ffffff;
    border: 1px solid #d9e2ee;
    border-radius: 8px;
    padding: 10px;
    font-family: Consolas, monospace;
}
QPushButton {
    background: #ffffff;
    border: 1px solid #c8d3e1;
    border-radius: 6px;
    padding: 9px 16px;
}
QPushButton:hover {
    background: #eef3f9;
}
QPushButton:disabled {
    color: #9aa7b7;
    background: #edf1f6;
}
#primaryButton {
    background: #206bc4;
    color: white;
    border-color: #206bc4;
    font-weight: 700;
}
#primaryButton:hover {
    background: #1b5daa;
}
"""


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
