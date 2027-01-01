FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py documents.py career.py views.py engine.py header.html install.html india.joblib ./
COPY visuals/ visuals/
COPY .streamlit/config.toml .streamlit/config.toml
RUN useradd -m offerlens
USER offerlens
ENV PYTHONDONTWRITEBYTECODE=1
EXPOSE 8501
CMD ["sh","-c","exec python -m streamlit run app.py --server.headless=true --server.address=0.0.0.0 --server.maxUploadSize=10 --server.port=${PORT:-8501}"]
