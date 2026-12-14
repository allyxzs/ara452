.PHONY: demo test serve grafico assets check

demo:
	./bin/ara452 demo

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

serve:
	./bin/ara452 serve

grafico:
	./bin/ara452 grafico

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara452 grafico /tmp/ara452-grafico.svg
	diff assets/grafico.svg /tmp/ara452-grafico.svg
