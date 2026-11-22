# Environnement d'execution reproductible du PFA 07 (Linux, CPU).
# Construction :  docker build -t pfa07 .
# Execution    :  docker run --rm -v "<chemin>/projet:/work" pfa07 python reproduire.py
FROM python:3.11.9-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TF_CPP_MIN_LOG_LEVEL=1

WORKDIR /work
COPY requirements.txt /tmp/requirements.txt
RUN pip install --upgrade pip==24.0 && pip install -r /tmp/requirements.txt

CMD ["python", "reproduire.py"]
