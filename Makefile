.PHONY: setup env test status

setup:
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt
	@test -f .env || cp .env.example .env
	@echo "Setup complete. Activate with: source .venv/bin/activate"

env:
	@test -f .env || cp .env.example .env
	@echo ".env ready (edit keys/mode as needed)."

test:
	.venv/bin/pytest -q

status:
	git status -s
