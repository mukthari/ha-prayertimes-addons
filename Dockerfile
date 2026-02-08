# Use Alpine-based Python for smaller size
FROM python:3.9-alpine

# Install system dependencies
RUN apk add --no-cache \
    gcc \
    musl-dev \
    libffi-dev \
    openssl-dev

# Copy run script
COPY run.sh /
RUN chmod a+x /run.sh

# Copy application
COPY prayer_app.py /

# Create data directory
RUN mkdir -p /data

# Set working directory
WORKDIR /data

# Run the startup script
CMD ["/run.sh"]