FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    gcc \
    g++ \
    git \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app.py .
COPY src ./src
COPY img ./img
COPY .streamlit/config.toml .streamlit/config.toml
EXPOSE 8501

CMD ["streamlit", "run", "app.py"]
