FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MEDISAFE_CONTAINER=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 appuser
COPY analysis/integrated/requirements.txt /app/analysis/integrated/requirements.txt
RUN pip install --no-cache-dir -r /app/analysis/integrated/requirements.txt
COPY --chown=appuser:appuser analysis/integrated/ /app/analysis/integrated/
COPY --chown=appuser:appuser data/metformin_label.xml /app/data/metformin_label.xml
RUN mkdir -p /app/analysis && chown appuser:appuser /app/analysis
USER appuser
EXPOSE 8765
CMD ["python", "-B", "analysis/integrated/app.py"]
