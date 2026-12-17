.PHONY: build test demo grafico serve assets check clean
build:
	./bin/ara1346 --version
test:
	python3 -m unittest discover -s tests -v
demo:
	./bin/ara1346 demo
grafico:
	./bin/ara1346 grafico assets/grafico.svg
serve:
	./bin/ara1346 serve
assets:
	python3 tools/make_assets.py
check: test
	./bin/ara1346 grafico /tmp/ara1346-grafico-check.svg
	diff assets/grafico.svg /tmp/ara1346-grafico-check.svg
	./bin/ara1346 demo > /dev/null
	./bin/ara1346 guide exemplo/roteiro.json > /dev/null
clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
