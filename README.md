# Image to Text OCR Desktop App

![GUI](./img.png)

## Features

- Drag and drop an image into the upload area.
- Press `Ctrl+V` while the app is focused to paste an image from the clipboard.
- Select an image with the `Browse` button.
- Pick a Tesseract language from the top card row, with `Any` selected by default.
- Convert with local Tesseract OCR.
- Copy the result to the clipboard or save it as a `.txt` file.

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

## TODO

- UI
    - map languages to more descriptive labels (CES -> cs or Čeština)
    - equal spacing of buttons
    - show tesseract version
    - fixed height status bar
    - test if more languages fit window size
