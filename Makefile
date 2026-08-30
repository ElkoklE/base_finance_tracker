.PHONY: install bot api test clean

install:
	pip install -r requirements.txt

bot:
	python -m app.bot

api:
	python -m app.api

test:
	pytest

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .pytest_cache
