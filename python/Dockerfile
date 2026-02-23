FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default entrypoint — override with command in K8s/compose
# python -m cmd.collector
# python -m cmd.analyzer
# python -m cmd.cleaner
ENTRYPOINT ["python", "-m"]
CMD ["cmd.collector"]
