# Quantum Momentum Strategy - Championship Edition
FROM python:3.11-slim

WORKDIR /app

# Copy base infrastructure
COPY base-bot-template/ /app/base/

# Copy quantum momentum strategy
COPY quantum-momentum-strategy/ /app/strategy/

# Install dependencies
RUN pip install --no-cache-dir -r /app/strategy/requirements.txt

# Set working directory to strategy
WORKDIR /app/strategy

# Run the bot
CMD ["python", "startup.py"]
