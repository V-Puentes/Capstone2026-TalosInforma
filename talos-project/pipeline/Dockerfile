FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && python -c "import nltk; nltk.download('stopwords')"
COPY . .
CMD ["python", "run_pipeline.py"]