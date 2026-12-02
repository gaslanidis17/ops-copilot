# One image with everything: the React dashboard is built in a Node stage,
# then served by FastAPI next to the API, so the demo is a single container.

# --- Stage 1: build the dashboard ---
FROM node:20-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- Stage 2: the API ---
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY playbook/ playbook/
COPY --from=frontend /frontend/dist frontend/dist

# The database is built on startup (see app/main.py), so it isn't in the image.
# Hosts set PORT; 8000 is the local default.
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
