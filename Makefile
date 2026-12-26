PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
.PHONY: check test demo demo-l3 demo-l3-v1 lint

check:
	$(PYTHON) -m compileall -q evaluation tests examples
	$(PYTHON) -c 'from evaluation import CALCULATORS, load_standards_registry; print(len(load_standards_registry()), "standards,", len(CALCULATORS), "calculators")'

test:
	PYTHONPATH=. $(PYTHON) -m unittest discover -s tests -v

demo:
	PYTHONPATH=. $(PYTHON) examples/cradle_to_grave_demo.py

demo-l3:
	PYTHONPATH=. $(PYTHON) examples/layer3_v2_demo.py

demo-l3-v1:
	PYTHONPATH=. $(PYTHON) examples/layer3_method_eval_demo.py

# Optional: requires ruff installed in the active environment
lint:
	$(PYTHON) -m ruff check evaluation tests examples
