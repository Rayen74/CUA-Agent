# Computer-Use Agent (CUA)

OS-independent Computer-Use Agent (PFA) built around screenshot-based perception and simulated human mouse/keyboard interaction.

## Setup (Windows PowerShell)

From a fresh clone:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

## Running Tests

Unit tests (mocked, safe — no real desktop actions):

```powershell
python -m pytest tests/unit -v
```

Coverage report:

```powershell
python -m pytest --cov=cua
```

Linter:

```powershell
ruff check .
```

## Manual Smoke Test (Windows)

Captures the primary screen, verifies dimensions, and moves the cursor to the center of the screen without clicking or typing:

```powershell
python tests/manual_smoke_test.py
```
