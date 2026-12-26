FROM python:3.12-slim
WORKDIR /workspace
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY tests tests
COPY sql sql
COPY scripts scripts
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8080"]
