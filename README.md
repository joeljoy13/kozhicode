# Kozhicode Studio

Windows desktop IDE for writing and running Kozhicode programs.

## Requirements

- Python 3.11
- Tkinter (bundled with standard Python on Windows)
- PyInstaller (for packaging)

## Run in Development

```powershell
cd kozhicode_studio
python main.py
```

## Build Standalone EXE (No Python Required at Runtime)

```powershell
cd kozhicode_studio
python -m pip install pyinstaller
pyinstaller --noconfirm --clean --windowed --onefile --name "KozhicodeStudio" main.py
```

Output executable:

`dist\KozhicodeStudio.exe`

## Command Line Runner

```powershell
cd kozhicode_studio
python runner.py your_program.kozh
```

## Kozhicode Keywords

All language keywords are centralized in:

`keywords.py`

Changing values in `KEYWORDS` updates the language syntax.
