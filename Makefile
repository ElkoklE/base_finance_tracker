.PHONY: install bot api metrics test clean

install:
	pip install -r requirements.txt

bot:
	python -m app.bot

api:
	python -m app.api

metrics:
	python -m app.metrics_cli

test:
	pytest

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .pytest_cache
