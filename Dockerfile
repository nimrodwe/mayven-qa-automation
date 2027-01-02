# Playwright's official image: Python, Chromium and its system libraries, matching playwright==1.66.1
FROM mcr.microsoft.com/playwright/python:v1.66.1-noble

WORKDIR /app
ENV PYTHONIOENCODING=utf-8 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Extra pytest options can be added at the end of "docker run", e.g. -m code_change
ENTRYPOINT ["pytest"]
