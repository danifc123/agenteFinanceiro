FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir .

RUN useradd --system --no-create-home api
USER api

EXPOSE 5188

# As tabelas e os dados padrão são criados automaticamente na subida (app/bootstrap.py).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "5188"]
