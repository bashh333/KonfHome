PYTHON ?= python3
VENV = .venv
BIN = $(VENV)/bin

.PHONY: install test examples clean

install:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install -r requirements-dev.txt

test:
	$(BIN)/python -m pytest -v

examples:
	for f in examples/*.conf; do \
		./run.sh -o "$${f%.conf}.toml" < "$$f" || exit 1; \
		echo "== $${f%.conf}.toml"; cat "$${f%.conf}.toml"; \
	done

clean:
	rm -rf $(VENV) .pytest_cache examples/*.toml
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
