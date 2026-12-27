FROM python:3.13-alpine
WORKDIR /app
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ .
ENV PYTHONUNBUFFERED=1
EXPOSE 8099
CMD ["python", "-m", "plan"]
