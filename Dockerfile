# RouteX web app under gunicorn. Bundled synthetic graphs only; no third-party data.
#   docker build -t routex .
#   docker run --rm -p 8000:8000 routex        # then open http://localhost:8000
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements-lock.txt ./
RUN pip install --no-cache-dir -r requirements-lock.txt

COPY app.py routing.py LICENSE ./
COPY routex/ routex/
COPY templates/ templates/
COPY static/ static/
COPY data/fixture/ data/fixture/
COPY data/geo/ data/geo/

RUN useradd --create-home --uid 10001 routex
USER routex

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"
CMD ["gunicorn", "--workers", "2", "--bind", "0.0.0.0:8000", "app:app"]
