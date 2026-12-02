PYTHON ?= python3
VENV = .venv

.PHONY: setup test

setup:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install -r requirements.txt

test:
	PYTHONPATH=src $(VENV)/bin/python -m unittest discover -s tests -v
