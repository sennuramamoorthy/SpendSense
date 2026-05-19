FROM python:3.11-slim

WORKDIR /app

# Install deps first for better layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App code + DDL
COPY app ./app
COPY db ./db

# Generate seed JSON at build time. The seeder loads it into Postgres at startup
# (via the lifespan hook in app/main.py) when the DB is empty.
RUN python -m app.data_gen

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
