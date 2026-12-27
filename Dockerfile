FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api.py dashboard.py users.py analyze.py build_common.py ./
RUN useradd --create-home appuser
USER appuser
