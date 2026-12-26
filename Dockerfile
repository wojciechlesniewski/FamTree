FROM python:3.13-alpine
WORKDIR /app
COPY server.py index.html ./
COPY przyklad ./przyklad
ENV HOST=0.0.0.0 PORT=8080 DATA_DIR=/app/data PYTHONDONTWRITEBYTECODE=1
# A new volume inherits the owner of this directory.
RUN adduser -D -u 1000 app && install -d -o app -g app /app/data
USER app
EXPOSE 8080
CMD ["python", "server.py"]
