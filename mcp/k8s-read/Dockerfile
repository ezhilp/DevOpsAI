FROM python:3.12-slim AS base

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt


FROM base AS test

ARG CACHE_BUST=1

COPY app ./app
COPY tests ./tests

RUN pip install --no-cache-dir pytest pytest-cov

RUN echo "Running tests with CACHE_BUST=$CACHE_BUST"

RUN pytest tests \
    -vv \
    -q \
    --cov=app \
    --cov-report=term-missing \
    --cov-report=xml:/tmp/coverage.xml \
    --junitxml=/tmp/pytest-report.xml

FROM python:3.12-slim AS runtime

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY --from=base /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=base /usr/local/bin /usr/local/bin

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY app ./app
RUN echo "BUILD_MARKER_FLAT_TOOL_1234" > /BUILD_MARKER

RUN chown -R appuser:appgroup /app
USER appuser

EXPOSE 8000

ENTRYPOINT ["uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "8000"]