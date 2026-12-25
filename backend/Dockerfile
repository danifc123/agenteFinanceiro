FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

# Dependências exatas e com hash (requirements.lock); veja backend/README.md para regenerar.
COPY requirements.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements.lock

COPY pyproject.toml alembic.ini ./
COPY app ./app
COPY migrations ./migrations
RUN pip install --no-cache-dir --no-deps .

RUN useradd --system --no-create-home api
USER api

EXPOSE 5188

# As migrations e os dados padrão são aplicados automaticamente na subida (app/bootstrap.py).
# A hospedagem define a porta em PORT (padrão 5188); --proxy-headers respeita o HTTPS do proxy.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-5188} --proxy-headers --forwarded-allow-ips=*"]
