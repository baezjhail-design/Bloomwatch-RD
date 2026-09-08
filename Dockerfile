# Purpose: Build one image that runs the whole Bloom Watch RD product exactly the
#          way `python main.py` does -- React build served with the API and the
#          ESP32 simulator, one process, one port. This is the backup path; the
#          primary path is `python main.py` on the host.
# Inputs:  the repository (backend/, frontend/, scripts/, simulator/, main.py).
# Outputs: an image whose CMD is `python main.py`, listening on :8000.

# --- stage 1: compile the frontend -----------------------------------------
FROM node:22-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- stage 2: python runtime (api + static + simulator) -------------------
FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    DEMO_MODE=true \
    DEMO_FREEZE_CLOCK=true \
    RUN_SIMULATOR=true \
    OPEN_BROWSER=false
WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ backend/
COPY scripts/ scripts/
COPY simulator/ simulator/
COPY main.py ./
COPY --from=frontend /app/frontend/dist frontend/dist

EXPOSE 8000
CMD ["python", "main.py"]
