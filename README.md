# Image to Text OCR Desktop App

A small PyQt desktop app for extracting text from images with Tesseract OCR.

```python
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
```

## Features

- Drag and drop an image into the upload area.
- Press `Ctrl+V` while the app is focused to paste an image from the clipboard.
- Select an image with the `Browse` button.
- Convert with local Tesseract OCR.
- Copy the result to the clipboard or save it as a `.txt` file.

## Setup

Install Python dependencies:

```powershell
pip install -r requirements.txt
```

Install Tesseract OCR:

- Windows: install from the UB Mannheim build at <https://github.com/UB-Mannheim/tesseract/wiki>
- macOS: `brew install tesseract`
- Linux: use your package manager, for example `sudo apt install tesseract-ocr`

Make sure the `tesseract` command is available on your `PATH`.

## Run

```powershell
python app.py
```
