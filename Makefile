.PHONY: run

run:
	pip install -e .
	swingbot scan-market --universe nasdaq --index QQQ --vix ^VIX
