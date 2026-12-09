#!/usr/bin/env just --justfile

# We use this justfile to organize frequently-run commands and recipes
# in one place.

# To use this justfile, you must install "just" from
# [[https://github.com/casey/just]]. After that, run the "just"
# command from a terminal or command prompt to see a list of available recipes.


# Use bash to execute backticked lines.
set shell := ["bash", "-uc"]

# (Default) list all the just recipes.
list:
	@just --list


# Check that uv is installed and the lockfile is up to date.
check-py:
	uv --version
	uv lock --check

# Install all requirements for "graphsat" project (Python >= 3.11.5).
install: check-py
	uv sync
	uv run nbstripout --install
	# Consider running "just test" for testing the project.

# Update dependendencies (for package devs only).
update:
	uv self update
	uv lock --upgrade
	uv sync
	uv run pip-audit

# Lint and check the codebase for style.
lint:
	uv run ruff check graphsat/ tests/
	uv run ruff format --check graphsat/ tests/
	uv run interrogate -v --fail-under 82 graphsat/

# Auto-fix lint issues and format the code.
fmt:
	uv run ruff check --fix graphsat/ tests/
	uv run ruff format graphsat/ tests/

# Typecheck the code using ty.
typecheck files = "":
	uv run ty check {{files}}
	# Consider running "just lint" for linting the code.

# Run all the tests.
test flags = "--cov-report term-missing --cov=graphsat --cov-fail-under=62 -n auto":
	# Helpful command for debugging: just test "-x --ff -v -s --pdb"
	uv run pytest {{flags}}
	# To test Jupyter notebooks, uncomment the following:
	# uv run pytest --nbmake --nbmake-timeout=30 benchmarking/*.ipynb
	# Consider running "just typecheck" for statically checking types.

# Run the "if __name__ == "__main__" block of all the scripts.
mains:
	uv run python -m graphsat.cnf
	uv run python -m graphsat.graph
	uv run python -m graphsat.mhgraph
	uv run python -m graphsat.sat


# Remove cache files.
clean:
	rm -rf **/__pycache__
	rm -rf graphsat/__pycache__
	rm -rf graphsat/test/__pycache__


# Create etags for Emacs navigation.
tags:
	etags graphsat/*.py


ORG_FILES := "benchmarking.org"
TEX_FILES := "benchmarking.tex"
PY_FILES := ""

# Convert org file to tex file using emacs script `lisp_code.el`
org2tex:
	cd benchmarking && emacs -l lisp_code.el --batch {{ORG_FILES}} -f org-latex-export-to-latex --kill


# Convert tex file to pdf file using latexmk.
tex2pdf:
	cd benchmarking && latexmk -pdflatex=lualatex -pdf -shell-escape {{TEX_FILES}}


# Convert org file to python and compare with direct-python copy.
org2py:
	emacs --batch {{ORG_FILES}} -f org-babel-tangle --kill
	git diff {{ORG_FILES}} {{PY_FILES}}
