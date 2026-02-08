#!/usr/bin/env python3
from flask import Flask, jsonify, request, render_template_string
from prayer_times_calculator import PrayerTimesCalculator
from datetime import datetime, timedelta
import pytz
from geopy.geocoders import Nominatim
import json
import math
from waitress import serve
import os
import logging
import requests
from dateutil import parser

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# HTML Template with CSS and JavaScript - UPDATED WITH DATE DISPLAYS
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Prayer Times - {{ city }}</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a237e 0%, #311b92 100%);
            color: #fff;
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        header {
            text-align: center;
            padding: 30px 0;
            background: rgba(0, 0, 0, 0.3);
            border-radius: 15px;
            margin-bottom: 30px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        h1 {
            font-size: 2.5rem;
            margin-bottom: 10px;
            color: #4fc3f7;
            text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
        }
        
        .location {
            font-size: 1.2rem;
            opacity: 0.9;
            margin-bottom: 15px;
            color: #bbdefb;
        }
        
        .date-info {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin-top: 20px;
            text-align: center;
        }
        
        @media (max-width: 768px) {
            .date-info {
                grid-template-columns: 1fr;
                gap: 10px;
            }
        }
        
        .date-card {
            background: rgba(255, 255, 255, 0.1);
            padding: 15px;
            border-radius: 10px;
            backdrop-filter: blur(5px);
        }
        
        .date-label {
            font-size: 0.9rem;
            color: #bbdefb;
            margin-bottom: 5px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .date-value {
            font-size: 1.3rem;
            font-weight: bold;
            color: #fff;
        }
        
        .hijri-date {
            color: #ffd700;
            font-family: 'Times New Roman', serif;
        }
        
        .controls {
            background: rgba(0, 0, 0, 0.4);
            padding: 20px;
            border-radius: 15px;
            margin-bottom: 30px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .form-group {
            margin-bottom: 15px;
        }
        
        label {
            display: block;
            margin-bottom: 5px;
            color: #bbdefb;
            font-weight: bold;
        }
        
        select, input {
            width: 100%;
            padding: 10px;
            border: none;
            border-radius: 8px;
            background: rgba(255, 255, 255, 0.1);
            color: white;
            font-size: 1rem;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        select:focus, input:focus {
            outline: none;
            border-color: #4fc3f7;
            box-shadow: 0 0 0 2px rgba(79, 195, 247, 0.3);
        }
        
        button {
            background: linear-gradient(45deg, #2196F3, #21CBF3);
            color: white;
            border: none;
            padding: 12px 30px;
            border-radius: 8px;
            font-size: 1rem;
            cursor: pointer;
            transition: transform 0.3s, box-shadow 0.3s;
            font-weight: bold;
            width: 100%;
        }
        
        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(33, 203, 243, 0.4);
        }
        
        .main-content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 30px;
        }
        
        @media (max-width: 768px) {
            .main-content {
                grid-template-columns: 1fr;
            }
        }
        
        .prayer-times {
            background: rgba(0, 0, 0, 0.4);
            padding: 25px;
            border-radius: 15px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .countdown {
            background: rgba(0, 0, 0, 0.4);
            padding: 25px;
            border-radius: 15px;
            text-align: center;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .prayer-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 15px;
            margin-top: 20px;
        }
        
        .prayer-card {
            background: rgba(255, 255, 255, 0.1);
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            transition: transform 0.3s, box-shadow 0.3s;
            border: 2px solid transparent;
        }
        
        .prayer-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
        }
        
        .prayer-card.current {
            border-color: #4fc3f7;
            background: rgba(79, 195, 247, 0.2);
            transform: scale(1.05);
            box-shadow: 0 0 20px rgba(79, 195, 247, 0.3);
        }
        
        .prayer-card.jumuah {
            border-color: #ffd700;
            background: rgba(255, 215, 0, 0.2);
        }
        
        .prayer-name {
            font-size: 1.2rem;
            color: #bbdefb;
            margin-bottom: 5px;
            font-weight: 600;
        }
        
        .prayer-time {
            font-size: 1.5rem;
            font-weight: bold;
            color: #fff;
            font-family: 'Courier New', monospace;
        }
        
        .iqamah-time {
            font-size: 0.9rem;
            color: #4fc3f7;
            margin-top: 5px;
            font-weight: 600;
        }
        
        .countdown-timer {
            font-size: 3rem;
            font-weight: bold;
            color: #4fc3f7;
            margin: 20px 0;
            font-family: 'Courier New', monospace;
            text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
        }
        
        .next-event {
            font-size: 1.3rem;
            margin-bottom: 10px;
            color: #bbdefb;
        }
        
        .next-event-name {
            font-size: 1.5rem;
            color: #ffd700;
            margin-bottom: 20px;
            font-weight: bold;
        }
        
        .extra-times {
            background: rgba(0, 0, 0, 0.4);
            padding: 25px;
            border-radius: 15px;
            margin-top: 30px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .extra-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
            margin-top: 20px;
        }
        
        @media (max-width: 768px) {
            .extra-grid {
                grid-template-columns: repeat(2, 1fr);
            }
        }
        
        .extra-card {
            background: rgba(255, 255, 255, 0.1);
            padding: 15px;
            border-radius: 10px;
            text-align: center;
            transition: transform 0.3s;
        }
        
        .extra-card:hover {
            transform: translateY(-2px);
        }
        
        .extra-name {
            font-size: 1rem;
            color: #bbdefb;
            margin-bottom: 5px;
            font-weight: 600;
        }
        
        .extra-time {
            font-size: 1.2rem;
            font-weight: bold;
            color: #fff;
            font-family: 'Courier New', monospace;
        }
        
        .footer {
            text-align: center;
            margin-top: 30px;
            padding: 20px;
            color: rgba(255, 255, 255, 0.7);
            font-size: 0.9rem;
            background: rgba(0, 0, 0, 0.3);
            border-radius: 10px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .current-time {
            font-size: 1.1rem;
            color: #4fc3f7;
            margin-top: 10px;
            font-family: 'Courier New', monospace;
        }
        
        .azan-indicator {
            font-size: 0.8rem;
            color: #4fc3f7;
            background: rgba(79, 195, 247, 0.2);
            padding: 3px 8px;
            border-radius: 10px;
            margin-top: 5px;
            display: inline-block;
        }
        
        .iqamah-indicator {
            font-size: 0.8rem;
            color: #ffd700;
            background: rgba(255, 215, 0, 0.2);
            padding: 3px 8px;
            border-radius: 10px;
            margin-top: 5px;
            display: inline-block;
        }
        
        .event-type {
            font-size: 0.9rem;
            color: #ffd700;
            margin-top: 10px;
            font-weight: 600;
        }
        
        .jumuah-note {
            font-size: 0.9rem;
            color: #ffd700;
            margin-top: 10px;
            font-style: italic;
            background: rgba(255, 215, 0, 0.1);
            padding: 8px;
            border-radius: 5px;
            border-left: 3px solid #ffd700;
        }
        
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            background: linear-gradient(45deg, #4fc3f7, #2196F3);
            color: white;
            padding: 15px 25px;
            border-radius: 10px;
            box-shadow: 0 5px 20px rgba(0, 0, 0, 0.3);
            display: none;
            z-index: 1000;
            font-weight: 600;
            max-width: 400px;
            animation: slideIn 0.3s ease;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        @keyframes slideIn {
            from {
                transform: translateX(100%);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
        
        .loading {
            display: flex;
            justify-content: center;
            align-items: center;
            height: 200px;
            font-size: 1.5rem;
            color: #bbdefb;
        }
        
        .loading:after {
            content: '...';
            animation: dots 1.5s steps(4, end) infinite;
        }
        
        @keyframes dots {
            0%, 20% { content: '.'; }
            40% { content: '..'; }
            60%, 100% { content: '...'; }
        }
        
        .current-date {
            font-size: 1.1rem;
            color: #4fc3f7;
            margin-top: 5px;
        }
        
        .day-highlight {
            background: rgba(79, 195, 247, 0.2);
            padding: 3px 10px;
            border-radius: 20px;
            display: inline-block;
            margin-bottom: 10px;
        }
        
        .hijri-arabic {
            font-family: 'Arial', sans-serif;
            font-size: 1.1rem;
            direction: rtl;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🕌 JAMIA MASJID</h1>
            <h2>Neduntheru,India</h2>
            
            <div class="date-info">
                <div class="date-card">
                    <div class="date-label">Day</div>
                    <div class="date-value day-highlight">{{ day_name }}</div>
                </div>
                
                <div class="date-card">
                    <div class="date-label">English Date</div>
                    <div class="date-value">{{ english_date }}</div>
                </div>
                
                <div class="date-card">
                    <div class="date-label">Hijri Date</div>
                    <div class="date-value hijri-date">
                        {{ hijri_date }}
                        {% if hijri_date_arabic %}
                        <div class="hijri-arabic">{{ hijri_date_arabic }}</div>
                        {% endif %}
                    </div>
                </div>
            </div>
            
            <div class="current-time" id="currentTime"></div>
            <div class="current-date" id="currentDate"></div>
        </header>
        
        <div class="controls">
            <div class="form-group">
                <label for="method">Calculation Method:</label>
                <select id="method" onchange="updateMethod(this.value)">
                    <option value="isna" {% if method == 'isna' %}selected{% endif %}>Islamic Society of North America (ISNA)</option>
                    <option value="karachi" {% if method == 'karachi' %}selected{% endif %}>University of Islamic Sciences, Karachi</option>
                    <option value="mwl" {% if method == 'mwl' %}selected{% endif %}>Muslim World League</option>
                    <option value="makkah" {% if method == 'makkah' %}selected{% endif %}>Umm al-Qura University, Makkah</option>
                    <option value="egypt" {% if method == 'egypt' %}selected{% endif %}>Egyptian General Authority of Survey</option>
                </select>
            </div>
            
            <div class="form-group">
                <label for="city">City:</label>
                <input type="text" id="city" value="{{ city }}" placeholder="Enter city name">
            </div>
            
            <div class="form-group">
                <label for="country">Country:</label>
                <input type="text" id="country" value="{{ country }}" placeholder="Enter country name">
            </div>
            
            <button onclick="updateLocation()">Update Location & Method</button>
        </div>
        
        <div class="main-content">
            <div class="prayer-times">
                <h2>Today's Prayer Times</h2>
                <div class="prayer-grid" id="prayerGrid">
                    <!-- Prayer times will be populated here -->
                </div>
            </div>
            
            <div class="countdown">
                <h2>Countdown</h2>
                <div class="next-event" id="nextEventType">Next:</div>
                <div class="next-event-name" id="nextEventName">Loading...</div>
                <div class="countdown-timer" id="countdown">00:00:00</div>
                <div class="event-type" id="eventType">Azan Time</div>
            </div>
        </div>
        
        <div class="extra-times">
            <h2>Additional Times</h2>
            <div class="extra-grid" id="extraGrid">
                <!-- Extra times will be populated here -->
            </div>
        </div>
        
        <div class="footer">
            <div>Prayer Times Calculator | Multi-Architecture Docker Support</div>
            <div style="margin-top: 10px; font-size: 0.8rem; color: #4fc3f7;">
                Coordinates: {{ "%.4f"|format(latitude) }}°N, {{ "%.4f"|format(longitude) }}°E | 
                Method: {{ method_display }} | Timezone: {{ timezone }}
            </div>
        </div>
    </div>
    
    <div class="notification" id="notification"></div>
    
    <script>
        let prayerTimes = {{ prayer_times|tojson }};
        let currentPrayer = "{{ current_prayer }}";
        let nextEvent = {{ next_event|tojson }};
        
        function showNotification(message, type = 'info') {
            const notification = document.getElementById('notification');
            notification.textContent = message;
            notification.style.display = 'block';
            
            if (type === 'success') {
                notification.style.background = 'linear-gradient(45deg, #4CAF50, #2E7D32)';
            } else if (type === 'error') {
                notification.style.background = 'linear-gradient(45deg, #f44336, #c62828)';
            } else if (type === 'warning') {
                notification.style.background = 'linear-gradient(45deg, #FF9800, #EF6C00)';
            }
            
            setTimeout(() => {
                notification.style.display = 'none';
            }, 3000);
        }
        
        function formatTime(timeStr) {
            if (!timeStr || timeStr === '--:--') return '--:--';
            return timeStr;
        }
        
        function formatTime12Hour(timeStr) {
            if (!timeStr || timeStr === '--:--') return '--:--';
            
            try {
                const [hours, minutes] = timeStr.split(':');
                const hour = parseInt(hours);
                const ampm = hour >= 12 ? 'PM' : 'AM';
                const hour12 = hour % 12 || 12;
                return `${hour12}:${minutes.padStart(2, '0')} ${ampm}`;
            } catch (e) {
                return timeStr;
            }
        }
        
        function updatePrayerDisplay() {
            const prayerGrid = document.getElementById('prayerGrid');
            const prayers = [
                {name: 'Fajr', time: prayerTimes.fajr, iqamah: prayerTimes.fajr_iqamah, type: 'prayer'},
                {name: 'Sunrise', time: prayerTimes.sunrise, iqamah: '', type: 'sun'},
                {name: 'Dhuhr', time: prayerTimes.dhuhr, iqamah: prayerTimes.dhuhr_iqamah, type: 'prayer'},
                {name: 'Asr', time: prayerTimes.asr, iqamah: prayerTimes.asr_iqamah, type: 'prayer'},
                {name: 'Maghrib', time: prayerTimes.maghrib, iqamah: prayerTimes.maghrib_iqamah, type: 'prayer'},
                {name: 'Isha', time: prayerTimes.isha, iqamah: prayerTimes.isha_iqamah, type: 'prayer'},
                {name: 'Jumuah Azan', time: prayerTimes.jumuah_azan, iqamah: prayerTimes.jumuah_iqamah, type: 'jumuah'},
            ];
            
            prayerGrid.innerHTML = prayers.map(prayer => `
                <div class="prayer-card ${prayer.type === 'jumuah' ? 'jumuah' : ''} ${currentPrayer === prayer.name.toLowerCase().replace(' ', '_').replace('azan', '').replace('iqamah', '').trim() ? 'current' : ''}">
                    <div class="prayer-name">${prayer.name}</div>
                    <div class="prayer-time">${formatTime12Hour(prayer.time)}</div>
                    ${prayer.iqamah && prayer.iqamah !== '--:--' ? `<div class="iqamah-time">Iqamah: ${formatTime12Hour(prayer.iqamah)}</div>` : ''}
                    ${prayer.type === 'jumuah' ? '<div class="azan-indicator">Daily Jumuah Time</div>' : ''}
                </div>
            `).join('');
            
            const extraGrid = document.getElementById('extraGrid');
            const extraTimes = [
                {name: 'Ishraq', time: prayerTimes.ishraq},
                {name: 'Sunset', time: prayerTimes.sunset},
                {name: 'Midnight', time: prayerTimes.midnight},
                {name: 'First Third', time: prayerTimes.first_third}
            ];
            
            extraGrid.innerHTML = extraTimes.map(extra => `
                <div class="extra-card">
                    <div class="extra-name">${extra.name}</div>
                    <div class="extra-time">${formatTime12Hour(extra.time)}</div>
                </div>
            `).join('');
            
            updateCountdown();
        }
        
        function updateCountdown() {
            const now = new Date();
            const events = [];
            
            // Add all prayer events with their times
            const prayerEvents = [
                {name: 'Fajr Azan', time: prayerTimes.fajr, type: 'azan'},
                {name: 'Fajr Iqamah', time: prayerTimes.fajr_iqamah, type: 'iqamah'},
                {name: 'Dhuhr Azan', time: prayerTimes.dhuhr, type: 'azan'},
                {name: 'Dhuhr Iqamah', time: prayerTimes.dhuhr_iqamah, type: 'iqamah'},
                {name: 'Asr Azan', time: prayerTimes.asr, type: 'azan'},
                {name: 'Asr Iqamah', time: prayerTimes.asr_iqamah, type: 'iqamah'},
                {name: 'Maghrib Azan', time: prayerTimes.maghrib, type: 'azan'},
                {name: 'Maghrib Iqamah', time: prayerTimes.maghrib_iqamah, type: 'iqamah'},
                {name: 'Isha Azan', time: prayerTimes.isha, type: 'azan'},
                {name: 'Isha Iqamah', time: prayerTimes.isha_iqamah, type: 'iqamah'},
                {name: 'Jumuah Azan', time: prayerTimes.jumuah_azan, type: 'azan'},
                {name: 'Jumuah Iqamah', time: prayerTimes.jumuah_iqamah, type: 'iqamah'}
            ];
            
            // Convert event times to Date objects
            for (const event of prayerEvents) {
                if (event.time && event.time !== '--:--') {
                    const [hours, minutes] = event.time.split(':');
                    const eventTime = new Date(now);
                    eventTime.setHours(parseInt(hours), parseInt(minutes), 0, 0);
                    
                    // If the event time has already passed today, schedule it for tomorrow
                    if (eventTime <= now) {
                        eventTime.setDate(eventTime.getDate() + 1);
                    }
                    
                    events.push({
                        name: event.name,
                        time: eventTime,
                        type: event.type
                    });
                }
            }
            
            // Sort events by time
            events.sort((a, b) => a.time - b.time);
            
            // Find the next event
            let nextEvent = events[0];
            if (!nextEvent) {
                document.getElementById('nextEventName').textContent = 'No upcoming events';
                document.getElementById('countdown').textContent = '00:00:00';
                return;
            }
            
            // Update event display
            document.getElementById('nextEventName').textContent = nextEvent.name;
            document.getElementById('eventType').textContent = nextEvent.type === 'azan' ? 'Azan Time' : 'Iqamah Time';
            document.getElementById('nextEventType').textContent = nextEvent.type === 'azan' ? 'Next Azan:' : 'Next Iqamah:';
            
            // Update timer function
            function updateTimer() {
                const now = new Date();
                const diff = nextEvent.time - now;
                
                if (diff <= 0) {
                    // Event has arrived
                    const eventType = nextEvent.type === 'azan' ? 'azan' : 'iqamah';
                    const prayerName = nextEvent.name.replace(' Azan', '').replace(' Iqamah', '');
                    showNotification(`It's time for ${prayerName} ${eventType}!`, 'success');
                    setTimeout(() => location.reload(), 2000);
                    return;
                }
                
                const hours = Math.floor(diff / (1000 * 60 * 60));
                const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
                const seconds = Math.floor((diff % (1000 * 60)) / 1000);
                
                document.getElementById('countdown').textContent = 
                    `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
                
                // Change color when less than 5 minutes
                const countdownEl = document.getElementById('countdown');
                if (hours === 0 && minutes < 5) {
                    countdownEl.style.color = '#ff6b6b';
                } else {
                    countdownEl.style.color = '#4fc3f7';
                }
            }
            
            updateTimer();
            const timerInterval = setInterval(updateTimer, 1000);
            
            // Store interval for cleanup
            window.timerInterval = timerInterval;
        }
        
        function updateCurrentTime() {
            const now = new Date();
            
            // Update time
            const timeStr = now.toLocaleTimeString('en-US', { 
                hour12: true,
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
            document.getElementById('currentTime').textContent = `Current Time: ${timeStr}`;
            
            // Update date
            const dateOptions = { 
                weekday: 'long', 
                year: 'numeric', 
                month: 'long', 
                day: 'numeric' 
            };
            const dateStr = now.toLocaleDateString('en-US', dateOptions);
            document.getElementById('currentDate').textContent = dateStr;
        }
        
        function updateMethod(method) {
            localStorage.setItem('prayerMethod', method);
            showNotification(`Method changed to ${method.toUpperCase()}`, 'info');
        }
        
        function updateLocation() {
            const city = document.getElementById('city').value.trim();
            const country = document.getElementById('country').value.trim();
            const method = document.getElementById('method').value;
            
            if (!city) {
                showNotification('Please enter a city name', 'error');
                document.getElementById('city').focus();
                return;
            }
            
            if (!country) {
                showNotification('Please enter a country name', 'error');
                document.getElementById('country').focus();
                return;
            }
            
            showNotification('Updating prayer times...', 'info');
            
            const params = new URLSearchParams({
                city: encodeURIComponent(city),
                country: encodeURIComponent(country),
                method: method
            });
            
            window.location.href = `/?${params.toString()}`;
        }
        
        // Initialize
        document.addEventListener('DOMContentLoaded', function() {
            updatePrayerDisplay();
            updateCurrentTime();
            setInterval(updateCurrentTime, 1000);
            
            // Load saved method
            const savedMethod = localStorage.getItem('prayerMethod');
            if (savedMethod) {
                document.getElementById('method').value = savedMethod;
            }
            
            // Handle Enter key in input fields
            document.getElementById('city').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') updateLocation();
            });
            document.getElementById('country').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') updateLocation();
            });
            
            // Auto-refresh every hour
            setTimeout(() => {
                showNotification('Auto-refreshing prayer times...', 'info');
                setTimeout(() => location.reload(), 1000);
            }, 60 * 60 * 1000);
            
            // Show welcome notification
            setTimeout(() => {
                const now = new Date();
                const isFriday = now.getDay() === 5;
                if (isFriday) {
                    showNotification('Mubarak! Today is Friday.', 'warning');
                }
            }, 1500);
        });
        
        // Cleanup on page unload
        window.addEventListener('beforeunload', function() {
            if (window.timerInterval) {
                clearInterval(window.timerInterval);
            }
        });
    </script>
</body>
</html>
'''

# Prayer calculation methods mapping
METHODS = {
    'isna': 'Islamic Society of North America (ISNA)',
    'karachi': 'University of Islamic Sciences, Karachi',
    'mwl': 'Muslim World League',
    'makkah': 'Umm al-Qura University, Makkah',
    'egypt': 'Egyptian General Authority of Survey'
}

# Arabic month names for Hijri calendar
HIJRI_MONTHS = {
    1: 'Muharram',
    2: 'Safar',
    3: 'Rabi\' al-Awwal',
    4: 'Rabi\' al-Thani',
    5: 'Jumada al-Awwal',
    6: 'Jumada al-Thani',
    7: 'Rajab',
    8: 'Sha\'ban',
    9: 'Ramadan',
    10: 'Shawwal',
    11: 'Dhu al-Qi\'dah',
    12: 'Dhu al-Hijjah'
}

# Arabic day names
ARABIC_DAYS = {
    'Sunday': 'الأحد',
    'Monday': 'الاثنين',
    'Tuesday': 'الثلاثاء',
    'Wednesday': 'الأربعاء',
    'Thursday': 'الخميس',
    'Friday': 'الجمعة',
    'Saturday': 'السبت'
}

def get_hijri_date(gregorian_date):
    """Convert Gregorian date to Hijri date using API"""
    try:
        # Using Aladhan API for Hijri date conversion
        api_url = f"http://api.aladhan.com/v1/gToH/{gregorian_date.strftime('%d-%m-%Y')}"
        response = requests.get(api_url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            hijri = data['data']['hijri']
            
            day = hijri['day']
            month = HIJRI_MONTHS.get(int(hijri['month']['number']), hijri['month']['en'])
            year = hijri['year']
            
            # Format: Day Month Year (e.g., "15 Ramadan 1445")
            hijri_date_str = f"{day} {month} {year}"
            
            # Arabic version
            hijri_date_arabic = f"{hijri['day']} {hijri['month']['ar']} {hijri['year']}"
            
            return hijri_date_str, hijri_date_arabic
    except Exception as e:
        logger.error(f"Error fetching Hijri date: {e}")
    
    # Fallback calculation (approximate)
    try:
        # This is a rough approximation - for production, use a proper library like hijri-converter
        hijri_year = int((gregorian_date.year - 622) * 33 / 32)
        hijri_month = ((gregorian_date.month + 2) % 12) or 12
        hijri_day = gregorian_date.day
        
        month_name = HIJRI_MONTHS.get(hijri_month, f"Month {hijri_month}")
        hijri_date_str = f"{hijri_day} {month_name} {hijri_year} AH"
        
        return hijri_date_str, None
    except:
        return "Hijri date unavailable", None

def calculate_iqamah(prayer_time, prayer_name, default_offset=10):
    """Calculate Iqamah time for prayers except Dhuhr and Asr which are fixed"""
    try:
        # For Dhuhr and Asr, use fixed times
        if prayer_name.lower() == 'dhuhr':
            return '13:00'  # Fixed Dhuhr Iqamah at 01:00 PM
        elif prayer_name.lower() == 'asr':
            return '16:20'  # Fixed Asr Iqamah at 04:20 PM
            
        if not prayer_time or prayer_time == '--:--':
            return '--:--'
            
        prayer_dt = datetime.strptime(prayer_time, '%H:%M')
        
        # Different offsets for different prayers
        offsets = {
            'fajr': 25,
            'maghrib': 5,
            'isha': 20
        }
        
        offset = offsets.get(prayer_name.lower(), default_offset)
        iqamah_dt = prayer_dt + timedelta(minutes=offset)
        return iqamah_dt.strftime('%H:%M')
    except Exception as e:
        logger.error(f"Error calculating iqamah for {prayer_name}: {e}")
        return prayer_time if prayer_time else '--:--'

def get_coordinates(city, country):
    """Get coordinates for city and country"""
    try:
        geolocator = Nominatim(user_agent="prayer_times_app")
        location = geolocator.geocode(f"{city}, {country}", timeout=10)
        if location:
            logger.info(f"Found coordinates for {city}, {country}: {location.latitude}, {location.longitude}")
            return location.latitude, location.longitude
    except Exception as e:
        logger.error(f"Geocoding error: {e}")
    return None, None

def calculate_prayer_times(city, country, method):
    """Calculate prayer times for given location and method"""
    try:
        # Get coordinates
        latitude, longitude = get_coordinates(city, country)
        if not latitude or not longitude:
            # Default to Chennai if geocoding fails
            latitude, longitude = 13.0827, 80.2707
            logger.warning(f"Using default coordinates for Chennai: {latitude}, {longitude}")
        
        # Calculate prayer times
        calculator = PrayerTimesCalculator(
            latitude=latitude,
            longitude=longitude,
            calculation_method=method,
            date=str(datetime.now().date())
        )
        
        times = calculator.fetch_prayer_times()
        
        # Format times with FIXED TIMES for Dhuhr, Asr, and Jumuah
        prayer_times = {
            # Calculated times for Fajr, Maghrib, Isha
            'fajr': times.get('Fajr', '--:--'),
            'sunrise': times.get('Sunrise', '--:--'),
            
            # FIXED TIMES as per requirements
            'dhuhr': '12:40',  # Fixed at 12:40 PM
            'asr': '16:00',    # Fixed at 04:00 PM
            
            'maghrib': times.get('Maghrib', '--:--'),
            'isha': times.get('Isha', '--:--'),
            'midnight': times.get('Midnight', '--:--'),
            
            # Fixed Iqamah times as per requirements
            'fajr_iqamah': calculate_iqamah(times.get('Fajr', ''), 'fajr'),
            'dhuhr_iqamah': '13:00',  # Fixed at 01:00 PM
            'asr_iqamah': '16:20',    # Fixed at 04:20 PM
            'maghrib_iqamah': calculate_iqamah(times.get('Maghrib', ''), 'maghrib'),
            'isha_iqamah': calculate_iqamah(times.get('Isha', ''), 'isha'),
            
            # Fixed Jumuah times as per requirements (daily)
            'jumuah_azan': '13:00',   # Fixed at 01:00 PM
            'jumuah_iqamah': '13:30', # Fixed at 01:30 PM
            
            # Calculate additional times
            'sunset': times.get('Maghrib', '--:--'),  # Sunset same as Maghrib
            'ishraq': calculate_ishraq(times.get('Sunrise', '')),
            'first_third': calculate_first_third(times.get('Isha', ''), times.get('Fajr', ''))
        }
        
        return prayer_times, latitude, longitude
        
    except Exception as e:
        logger.error(f"Error calculating prayer times: {e}")
        # Return default times with fixed values
        return get_default_times(), 13.0827, 80.2707

def calculate_ishraq(sunrise_time):
    """Calculate Ishraq time (15 minutes after sunrise)"""
    try:
        if not sunrise_time or sunrise_time == '--:--':
            return '--:--'
        sunrise_dt = datetime.strptime(sunrise_time, '%H:%M')
        ishraq_dt = sunrise_dt + timedelta(minutes=15)
        return ishraq_dt.strftime('%H:%M')
    except:
        return sunrise_time if sunrise_time else '--:--'

def calculate_first_third(isha_time, fajr_time):
    """Calculate first third of night"""
    try:
        if not isha_time or not fajr_time or isha_time == '--:--' or fajr_time == '--:--':
            return '--:--'
            
        isha_dt = datetime.strptime(isha_time, '%H:%M')
        fajr_dt = datetime.strptime(fajr_time, '%H:%M')
        
        if fajr_dt < isha_dt:
            fajr_dt = fajr_dt + timedelta(days=1)
        
        night_duration = (fajr_dt - isha_dt).seconds
        first_third_dt = isha_dt + timedelta(seconds=night_duration / 3)
        
        return first_third_dt.strftime('%H:%M')
    except:
        return '--:--'

def get_default_times():
    """Return default prayer times with fixed values"""
    return {
        'fajr': '05:00',
        'sunrise': '06:15',
        'dhuhr': '12:40',  # Fixed
        'asr': '16:00',    # Fixed
        'maghrib': '18:15',
        'isha': '19:30',
        'midnight': '23:45',
        'fajr_iqamah': '05:20',
        'dhuhr_iqamah': '13:00',  # Fixed
        'asr_iqamah': '16:20',    # Fixed
        'maghrib_iqamah': '18:20',
        'isha_iqamah': '19:45',
        'jumuah_azan': '13:00',   # Fixed
        'jumuah_iqamah': '13:30', # Fixed
        'sunset': '18:15',
        'ishraq': '06:30',
        'first_third': '22:30'
    }

def get_current_prayer(prayer_times):
    """Determine which prayer is currently active"""
    try:
        now = datetime.now()
        current_time = now.strftime('%H:%M')
        
        prayers = [
            ('fajr', prayer_times.get('fajr', '--:--')),
            ('dhuhr', prayer_times.get('dhuhr', '--:--')),
            ('asr', prayer_times.get('asr', '--:--')),
            ('maghrib', prayer_times.get('maghrib', '--:--')),
            ('isha', prayer_times.get('isha', '--:--'))
        ]
        
        # Filter out invalid times
        valid_prayers = []
        for name, time in prayers:
            if time and time != '--:--':
                valid_prayers.append((name, time))
        
        if not valid_prayers:
            return 'none'
        
        for i, (prayer, time) in enumerate(valid_prayers):
            if current_time < time:
                if i == 0:
                    return valid_prayers[-1][0]
                return valid_prayers[i-1][0]
        
        return valid_prayers[-1][0]
    except Exception as e:
        logger.error(f"Error getting current prayer: {e}")
        return 'none'

def get_next_event(prayer_times):
    """Get the next event (azan or iqamah)"""
    try:
        now = datetime.now()
        current_date = now.date()
        
        # Define all events with their times and types
        events = [
            {'name': 'Fajr Azan', 'time': prayer_times.get('fajr', ''), 'type': 'azan'},
            {'name': 'Fajr Iqamah', 'time': prayer_times.get('fajr_iqamah', ''), 'type': 'iqamah'},
            {'name': 'Dhuhr Azan', 'time': prayer_times.get('dhuhr', ''), 'type': 'azan'},
            {'name': 'Dhuhr Iqamah', 'time': prayer_times.get('dhuhr_iqamah', ''), 'type': 'iqamah'},
            {'name': 'Asr Azan', 'time': prayer_times.get('asr', ''), 'type': 'azan'},
            {'name': 'Asr Iqamah', 'time': prayer_times.get('asr_iqamah', ''), 'type': 'iqamah'},
            {'name': 'Maghrib Azan', 'time': prayer_times.get('maghrib', ''), 'type': 'azan'},
            {'name': 'Maghrib Iqamah', 'time': prayer_times.get('maghrib_iqamah', ''), 'type': 'iqamah'},
            {'name': 'Isha Azan', 'time': prayer_times.get('isha', ''), 'type': 'azan'},
            {'name': 'Isha Iqamah', 'time': prayer_times.get('isha_iqamah', ''), 'type': 'iqamah'},
            {'name': 'Jumuah Azan', 'time': prayer_times.get('jumuah_azan', ''), 'type': 'azan'},
            {'name': 'Jumuah Iqamah', 'time': prayer_times.get('jumuah_iqamah', ''), 'type': 'iqamah'}
        ]
        
        # Filter valid events
        valid_events = []
        for event in events:
            if event['time'] and event['time'] != '--:--':
                try:
                    event_time = datetime.strptime(event['time'], '%H:%M').time()
                    event_dt = datetime.combine(current_date, event_time)
                    
                    # If event time has passed, schedule for tomorrow
                    if event_dt <= now:
                        event_dt = event_dt + timedelta(days=1)
                    
                    valid_events.append({
                        'name': event['name'],
                        'datetime': event_dt,
                        'type': event['type']
                    })
                except Exception as e:
                    logger.error(f"Error parsing time for {event['name']}: {e}")
                    continue
        
        if not valid_events:
            return {'name': 'No upcoming events', 'type': 'none'}
        
        # Sort by datetime and find the next one
        valid_events.sort(key=lambda x: x['datetime'])
        next_event = valid_events[0]
        
        # Return only the name and type for JSON serialization
        return {
            'name': next_event['name'],
            'type': next_event['type']
        }
        
    except Exception as e:
        logger.error(f"Error getting next event: {e}")
        return {'name': 'Error calculating next event', 'type': 'error'}

@app.route('/')
def index():
    """Main route displaying prayer times"""
    city = request.args.get('city', os.getenv('CITY', 'Neduntheru'))
    country = request.args.get('country', os.getenv('COUNTRY', 'India'))
    method = request.args.get('method', os.getenv('METHOD', 'karachi')).lower()
    
    # Get current date information
    now = datetime.now()
    day_name = now.strftime('%A')
    english_date = now.strftime('%B %d, %Y')
    hijri_date, hijri_date_arabic = get_hijri_date(now)
    
    prayer_times, lat, lon = calculate_prayer_times(city, country, method)
    current_prayer = get_current_prayer(prayer_times)
    next_event = get_next_event(prayer_times)
    
    return render_template_string(
        HTML_TEMPLATE,
        city=city,
        country=country,
        method=method,
        method_display=METHODS.get(method, 'ISNA'),
        day_name=day_name,
        english_date=english_date,
        hijri_date=hijri_date,
        hijri_date_arabic=hijri_date_arabic,
        prayer_times=prayer_times,
        current_prayer=current_prayer,
        next_event=next_event,
        latitude=lat,
        longitude=lon,
        timezone=os.getenv('TZ', 'Asia/Kolkata')
    )

@app.route('/api/prayer-times')
def api_prayer_times():
    """API endpoint for prayer times"""
    city = request.args.get('city', os.getenv('CITY', 'Chennai'))
    country = request.args.get('country', os.getenv('COUNTRY', 'India'))
    method = request.args.get('method', os.getenv('METHOD', 'isna')).lower()
    
    prayer_times, lat, lon = calculate_prayer_times(city, country, method)
    
    # Get date information
    now = datetime.now()
    day_name = now.strftime('%A')
    english_date = now.strftime('%B %d, %Y')
    hijri_date, hijri_date_arabic = get_hijri_date(now)
    
    return jsonify({
        'city': city,
        'country': country,
        'method': method,
        'method_display': METHODS.get(method, 'ISNA'),
        'date_info': {
            'day': day_name,
            'english_date': english_date,
            'hijri_date': hijri_date,
            'hijri_date_arabic': hijri_date_arabic
        },
        'coordinates': {'latitude': lat, 'longitude': lon},
        'prayer_times': prayer_times,
        'current_prayer': get_current_prayer(prayer_times),
        'next_event': get_next_event(prayer_times),
        'timestamp': datetime.now().isoformat(),
        'fixed_times_note': {
            'dhuhr_azan': '12:40 PM fixed',
            'dhuhr_iqamah': '01:00 PM fixed',
            'asr_azan': '04:00 PM fixed',
            'asr_iqamah': '04:20 PM fixed',
            'jumuah_azan': '01:00 PM fixed',
            'jumuah_iqamah': '01:30 PM fixed'
        }
    })

@app.route('/api/hijri-date')
def api_hijri_date():
    """API endpoint for Hijri date"""
    try:
        date_str = request.args.get('date')
        if date_str:
            target_date = parser.parse(date_str)
        else:
            target_date = datetime.now()
        
        hijri_date, hijri_date_arabic = get_hijri_date(target_date)
        
        return jsonify({
            'success': True,
            'gregorian': target_date.strftime('%Y-%m-%d'),
            'hijri': hijri_date,
            'hijri_arabic': hijri_date_arabic,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 400

@app.route('/health')
def health():
    """Health check endpoint"""
    now = datetime.now()
    hijri_date, _ = get_hijri_date(now)
    
    return jsonify({
        'status': 'healthy',
        'service': 'Prayer Times',
        'version': '2.1',
        'timestamp': datetime.now().isoformat(),
        'current_date': {
            'gregorian': now.strftime('%A, %B %d, %Y'),
            'hijri': hijri_date
        },
        'features': {
            'fixed_times': True,
            'jumuah': True,
            'countdown_timer': True,
            'hijri_date': True,
            'date_display': True
        }
    })

if __name__ == '__main__':
    print("="*70)
    print("🕌 JAMIA MASJID,NEDUNTHERU")
    print("="*70)
    print(f"Default Location: {os.getenv('CITY', 'Chennai')}, {os.getenv('COUNTRY', 'India')}")
    print(f"Default Method: {os.getenv('METHOD', 'isna')}")
    print(f"Timezone: {os.getenv('TZ', 'Asia/Kolkata')}")
    print("\n📅 DATE DISPLAY:")
    print(f"  Day: {datetime.now().strftime('%A')}")
    print(f"  English Date: {datetime.now().strftime('%B %d, %Y')}")
    hijri_date, _ = get_hijri_date(datetime.now())
    print(f"  Hijri Date: {hijri_date}")
    
    print("\n🕌 FIXED PRAYER TIMES:")
    print("  Dhuhr Azan: 12:40 PM")
    print("  Dhuhr Iqamah: 01:00 PM")
    print("  Asr Azan: 04:00 PM")
    print("  Asr Iqamah: 04:20 PM")
    print("  Jumuah Azan: 01:00 PM")
    print("  Jumuah Iqamah: 01:30 PM")
    print("\n" + "="*70)
    print(f"🌐 Server URL: http://0.0.0.0:8280")
    print(f"❤️  Health Check: http://0.0.0.0:8280/health")
    print(f"📊 API: http://0.0.0.0:8280/api/prayer-times")
    print(f"📅 Hijri API: http://0.0.0.0:8280/api/hijri-date")
    print("="*70)
    
    serve(app, host='0.0.0.0', port=8280)
