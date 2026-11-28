# Contributing

Thank you for your interest in contributing to ConeDesigner.

## Development setup

```bash
python -m venv .venv
```

Activate the environment, then install the project and dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

## Running the application

```bash
python main.py
```

## Before submitting

- Keep changes focused and preserve existing behavior.
- Run `python -m compileall -q main.py conedesigner`.
- Test the GUI and exports when a change affects those areas.
- Follow the existing Python formatting and naming conventions.
