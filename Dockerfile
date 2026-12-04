FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install GnuCOBOL and its compiler dependencies.
RUN apt-get update && apt-get install -y --no-install-recommends \
    gnucobol \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy the project source.
COPY . .

# Install the Python application.
RUN pip install --no-cache-dir .

# Compile the trusted COBOL demonstration programs.
RUN cobc -x \
    -I examples/loan_system/copybooks \
    -o examples/loan_system/loan_calculator \
    examples/loan_system/loan_calculator.cbl \
    && cobc -x \
    -o examples/interest_system/simple_interest \
    examples/interest_system/simple_interest.cbl \
    && chmod 755 \
    examples/loan_system/loan_calculator \
    examples/interest_system/simple_interest

# Create the upload directory.
RUN mkdir -p uploads/sources

EXPOSE 10000

CMD ["sh", "-c", "uvicorn dashboard.app:app --host 0.0.0.0 --port ${PORT:-10000}"]
