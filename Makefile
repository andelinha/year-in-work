# Common tasks. Run `make help` to list them.
CONTENT ?= examples/sample.json
OUT ?= out
THEME ?=
FORMAT ?= feed
ARGS = $(if $(THEME),--theme $(THEME)) --format $(FORMAT)

.PHONY: help install check stills video html gif test lint clean

help:            ## List the tasks
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'

install:         ## Install Python packages and Chromium
	pip install -r requirements.txt
	python -m playwright install chromium

check:           ## Show what this machine can render
	python3 scripts/render.py --check

stills:          ## One still per scene, to check layout (CONTENT=..., THEME=..., FORMAT=feed|story|square)
	python3 scripts/render.py $(CONTENT) $(OUT) --stills $(ARGS)

video:           ## Video, carousel PDF, share card and cover
	python3 scripts/render.py $(CONTENT) $(OUT) $(ARGS)

html:            ## Only the self-contained motion.html (no browser needed)
	python3 scripts/render.py $(CONTENT) $(OUT) --html-only $(ARGS)

gif:             ## Video plus a small preview GIF
	python3 scripts/render.py $(CONTENT) $(OUT) --gif $(ARGS)

test:            ## Run the tests
	python3 -m pytest -q

lint:            ## Lint the Python code
	ruff check .

clean:           ## Remove rendered output
	rm -rf $(OUT)
