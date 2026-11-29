PYTHON ?= python3
.PHONY: build test test-existing
build:
	$(PYTHON) tools/build.py
test: build test-existing
test-existing:
	$(PYTHON) tests/test_firmware.py
	$(PYTHON) tests/test_reconnect.py
	$(PYTHON) tests/test_toggle_atomic.py
	$(PYTHON) tests/test_led.py
