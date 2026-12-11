FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY mtd_controller.py .

RUN mkdir -p /var/log/mtd
CMD ["python", "mtd_controller.py"]
