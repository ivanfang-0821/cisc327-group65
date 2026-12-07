FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install runtime dependencies first so this layer is cached between code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# notification_service.py sits beside run.py and is imported by app/routes/rentals.py
COPY app/ app/
COPY run.py notification_service.py ./

EXPOSE 5000

# Bind to 0.0.0.0 so the server is reachable through the published port
CMD ["flask", "--app", "run", "run", "--host=0.0.0.0", "--port=5000"]
