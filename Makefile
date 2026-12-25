.PHONY: test check data zip

PLUGIN_FILES = _meta.lua main.lua hardstuff_core.lua words.tsv glosses.tsv DATA-LICENSES.md LICENSE README.md

test:
	uv run pytest -q

check:
	uv run ruff check
	uv run ruff format --check

data:
	uv run --group data python -m hardwords

zip:
	git archive --prefix=hardstuff.koplugin/ -o hardstuff.koplugin.zip HEAD $(PLUGIN_FILES)
