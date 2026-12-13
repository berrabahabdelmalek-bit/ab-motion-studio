FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt pyproject.toml ab_motion_cli.py ./
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --no-deps -e . \
    && playwright install chromium --with-deps

COPY assets ./assets
COPY javascript ./javascript
COPY python ./python
COPY templates ./templates
COPY examples ./examples
COPY tests ./tests

ENTRYPOINT ["ab-motion"]
CMD ["--help"]
