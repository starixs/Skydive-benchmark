PYTHON ?= python3
RUN = $(PYTHON) -B
.PHONY: help smoke check test verify audit index serve stats archive-test
help:
	@echo "make verify   Offline admission, controls, playback and reproducible index"
	@echo "make serve    Read-only local catalogue and recorded product views"
	@echo "make stats    Coverage and observed units"
	@echo "make index    Rebuild the offline catalogue"
	@echo "python bench.py --help   Prepare and execute original products"
smoke: test
	$(RUN) bench.py gate L0
	$(RUN) bench.py gate L1
test:
	$(RUN) -m unittest discover -s realtests -v
check: smoke
audit:
	$(RUN) bench.py audit
verify: smoke
	$(RUN) tools/real_index.py --check
serve:
	$(RUN) tools/serve.py
stats:
	$(RUN) bench.py stats
index:
	$(RUN) tools/real_index.py
archive-test:
	$(RUN) -m unittest discover -s tests -v
