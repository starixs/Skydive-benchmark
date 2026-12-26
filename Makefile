PYTHON ?= python3
RUN = $(PYTHON) -B
.PHONY: demo test check verify serve stats help index labs levels
help:
	@echo "make demo | test | check | verify | serve | stats | index | labs | levels"
demo:
	$(RUN) bench.py demo
test:
	$(RUN) -m unittest discover -s tests -v
check: test demo
	$(RUN) bench.py check
verify: test demo
	$(RUN) bench.py check --media
serve:
	$(RUN) tools/serve.py
stats:
	$(RUN) bench.py stats
index:
	$(RUN) tools/build.py
	$(RUN) tools/webdata.py
	$(RUN) tools/matrix.py
	$(RUN) tools/edge/audit_page.py
labs:
	$(RUN) tools/check_labs.py
levels:
	$(RUN) tools/edge/recheck.py
