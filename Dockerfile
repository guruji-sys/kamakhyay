FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt && apt-get purge -y gcc && apt-get autoremove -y
COPY public_app.py milan.py api.py analysis.py btr.py core.py doshas.py facts.py panchang.py places.py strength_vargas.py tables.py timeline.py yogas.py ./
COPY public ./public
COPY data ./data
COPY ephe ./ephe
RUN useradd -m web && chown -R web /app
USER web
EXPOSE 8080
CMD ["sh", "-c", "uvicorn public_app:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips='*'"]
