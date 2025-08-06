# Makefile for Telemedicine EMR Integration System

.PHONY: help install migrate test lint format clean docker-build docker-up docker-down

help:
	@echo "Available commands:"
	@echo "  install     - Install Python dependencies"
	@echo "  migrate     - Run Django migrations"
	@echo "  test        - Run tests"
	@echo "  lint        - Run linting checks"
	@echo "  format      - Format code with black and isort"
	@echo "  clean       - Clean up temporary files"
	@echo "  docker-build - Build Docker images"
	@echo "  docker-up   - Start Docker services"
	@echo "  docker-down - Stop Docker services"

install:
	pip install -r requirements.txt
	pre-commit install

migrate:
	python manage.py makemigrations
	python manage.py migrate

test:
	python manage.py test
	pytest

lint:
	flake8 .
	black --check .
	isort --check-only .

format:
	black .
	isort .

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .coverage htmlcov/

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d
	@echo "Services started. Django app available at http://localhost:8000"
	@echo "Grafana available at http://localhost:3000 (admin/admin)"
	@echo "Flower available at http://localhost:5555"

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

setup-dev: install migrate
	python manage.py collectstatic --noinput
	python manage.py createsuperuser --noinput || true

run-dev:
	python manage.py runserver

run-celery:
	celery -A telemedicine_emr worker --loglevel=info

run-celery-beat:
	celery -A telemedicine_emr beat --loglevel=info














