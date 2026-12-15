FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY examples ./examples
RUN pip install --no-cache-dir .

ENTRYPOINT ["masrishield"]
CMD ["scan", "examples/messages.txt"]
