# Use Home Assistant base image which has bashio
ARG BUILD_FROM
FROM $BUILD_FROM

# Install Python dependencies
RUN apk add --no-cache \
    python3 \
    py3-pip \
    gcc \
    musl-dev \
    libffi-dev \
    openssl-dev

# Create app directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy application files
COPY prayer_app.py .
COPY run.sh .

# Make run.sh executable
RUN chmod +x /app/run.sh

# Expose port
EXPOSE 8080

# Run the application
CMD ["/app/run.sh"]
