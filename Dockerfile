FROM python:3.12-slim
COPY app /app
COPY web /srv/web
COPY start.sh /start.sh
ENV AGENCY_APP=/app AGENCY_WEB=/srv/web AGENCY_DATA=/data PYTHONUNBUFFERED=1
WORKDIR /app
CMD ["/start.sh"]
