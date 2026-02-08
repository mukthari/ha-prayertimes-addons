#!/usr/bin/env bashio

# Load configuration values
CITY=$(bashio::config 'city')
COUNTRY=$(bashio::config 'country')
METHOD=$(bashio::config 'method')
TIMEZONE=$(bashio::config 'timezone')
PORT=$(bashio::config 'port')

# Export environment variables
export CITY="$CITY"
export COUNTRY="$COUNTRY"
export METHOD="$METHOD"
export TZ="$TIMEZONE"

# Log configuration
bashio::log.info "Starting Prayer Times Calculator..."
bashio::log.info "Configuration:"
bashio::log.info "  City: ${CITY}"
bashio::log.info "  Country: ${COUNTRY}"
bashio::log.info "  Method: ${METHOD}"
bashio::log.info "  Timezone: ${TIMEZONE}"

# Create app directory and change to it
cd /data

# Create requirements.txt
cat > requirements.txt << 'EOF'
Flask==2.3.3
prayer-times-calculator==0.0.8
geopy==2.3.0
pytz==2023.3
waitress==2.1.2
requests==2.31.0
python-dateutil==2.8.2
EOF

# Install dependencies
bashio::log.info "Installing Python dependencies..."
pip3 install --no-cache-dir -r requirements.txt

# Copy app file if it doesn't exist
if [ ! -f prayer_app.py ]; then
    cp /prayer_app.py /data/prayer_app.py
fi

bashio::log.info "Starting application on port ${PORT}..."

# Start the application
exec python3 /data/prayer_app.py