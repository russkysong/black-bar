.PHONY: security regress
security:
	python3 -m pip_audit --progress-spinner off .

# Contract regression set (tests/test_regression_contract_redact.py).
# Ends with one line: "REGRESSION: PASS" or "REGRESSION: FAIL (...)".
PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
regress:
	@$(PYTHON) -m pytest -m regression -v -rfE tests/test_regression_contract_redact.py; \
	status=$$?; \
	if [ $$status -eq 0 ]; then echo "REGRESSION: PASS"; else echo "REGRESSION: FAIL (pytest exit $$status)"; fi; \
	exit $$status
