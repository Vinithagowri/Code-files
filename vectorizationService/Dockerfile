FROM python:3.10-slim

WORKDIR /app

# COPY requirements.txt.txt /app/

# RUN pip install --upgrade pip && pip install -r requirements.txt.txt

RUN pip install nltk==3.9.1

RUN python -c "import nltk;nltk.download('stopwords')"

RUN pip install gunicorn==20.1.0

RUN pip install aiohttp==3.9.3

COPY . /app/

EXPOSE 80

CMD ["gunicorn", "--timeout", "0", "--workers", "1", "--bind", "0.0.0.0:80", "service:app"]
