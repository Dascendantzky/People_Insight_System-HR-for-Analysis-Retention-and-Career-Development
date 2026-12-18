FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY people_insights_app.py cost_benefit_simulator.py attrition_model.joblib beranda.html panduan.html PindahKarir.html ./
COPY static/theme.css static/motion.js static/hr-networking.webp ./static/

USER 65534:65534
EXPOSE 10000
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 2 people_insights_app:app"]
