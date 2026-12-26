FROM python:3.13-alpine
WORKDIR /app
COPY server.py index.html ./
COPY przyklad ./przyklad
ENV HOST=0.0.0.0 PORT=8080 DATA_DIR=/app/data PYTHONDONTWRITEBYTECODE=1
EXPOSE 8080
CMD ["python", "server.py"]
