FROM python:3.12-slim

WORKDIR /workspace

COPY task3-meeting-to-scope/requirements.txt /workspace/task3-meeting-to-scope/requirements.txt
RUN pip install --no-cache-dir -r /workspace/task3-meeting-to-scope/requirements.txt

COPY shared /workspace/shared
COPY task3-meeting-to-scope /workspace/task3-meeting-to-scope

WORKDIR /workspace/task3-meeting-to-scope
ENV PYTHONPATH=/workspace:/workspace/task3-meeting-to-scope

EXPOSE 8003
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003"]
