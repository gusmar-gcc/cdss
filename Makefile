.PHONY: setup test run demo generate-data deploy-gcp clean

setup:
	python3 -m venv .venv
	.venv/bin/pip install --index-url https://pypi.org/simple -r requirements.txt

test:
	PYTHONPATH=. .venv/bin/pytest -v

run:
	PYTHONPATH=. .venv/bin/uvicorn web.app:app --host 127.0.0.1 --port 8080 --reload

demo:
	PYTHONPATH=. .venv/bin/python workflow_cdss.py PAT-101

generate-data:
	PYTHONPATH=. .venv/bin/python data/dummy_generator.py

deploy-vertex:
	PYTHONPATH=. .venv/bin/python deployment/vertex_agent_platform/deploy_vertex.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
