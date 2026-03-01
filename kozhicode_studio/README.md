# Kozhicode Studio (PyQt6)

Modern desktop IDE for the Kozhicode meme programming language.

## Install

```powershell
cd kozhicode_studio
python -m pip install --upgrade pip
python -m pip install pyqt6 pyinstaller
```

## Run

```powershell
python main.py
```

## Build EXE (single file)

```powershell
pyinstaller --noconfirm --clean --windowed --onefile --name "KozhicodeStudio" --collect-all PyQt6 main.py
```

Output executable:

`dist\KozhicodeStudio.exe`

## Language Configuration

Edit `keywords.py` to customize Kozhicode keyword tokens.
The interpreter reloads `keywords.py` at runtime.
