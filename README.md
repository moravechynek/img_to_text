# Image to Text OCR Desktop App

![GUI](./img.png)

## Features

- Drag and drop an image into the upload area.
- Press `Ctrl+V` while the app is focused to paste an image from the clipboard.
- Select an image with the `Browse` button.
- Pick a Tesseract language from the top card row, with `Any` selected by default.
- Convert with local Tesseract OCR.
- Copy the result to the clipboard or save it as a `.txt` file.

## Code

line: 66

```python
# Převede obrázek na text, dostupné jsou i funkce
# image_to_boxes, image_to_data a další
# lang - jazyky z instalace tesseract
#      - seznam jazyků a významy jejich zkratek na:
# https://tesseract-ocr.github.io/tessdoc/Data-Files-in-different-versions.html
text = pytesseract.image_to_string(image, lang=self.language)
```

## Setup

Install Python dependencies:

```powershell
pip install -r requirements.txt
```

Install Tesseract OCR:

- Windows: install from the UB Mannheim build at <https://github.com/UB-Mannheim/tesseract/wiki>
    - add tesseract `WIN_TESSERACT_PATH` to `.env` file
- macOS: `brew install tesseract`
- Linux: use your package manager, for example `sudo apt install tesseract-ocr`

Make sure the `tesseract` command is available on your `PATH`.

## Run

```powershell
python app.py
```

## Sources

1. https://pypi.org/project/pytesseract/
2. https://tesseract-ocr.github.io/tessdoc/Data-Files-in-different-versions.html

Frontend was generated with GPT-5.5.
