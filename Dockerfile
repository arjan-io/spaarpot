FROM python:3.13-alpine
COPY app /app
CMD ["python", "-u", "/app/server.py"]
