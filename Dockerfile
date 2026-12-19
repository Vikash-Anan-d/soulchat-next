FROM python:3.13-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 APP_ENV=production
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m soul
COPY app app
COPY migrations migrations
COPY alembic.ini .
USER soul
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/ready')"
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
