# Real-Time Wearable Health Simulator

This simulator sends health readings to your FastAPI backend as though a real person is wearing a health device.

It does three things:

1. Registers a test user with WhatsApp number.
2. Streams normal daily wearable readings for baseline personalization.
3. Injects one emergency reading that should trigger a critical prediction and Twilio WhatsApp alert.

## Before running

Your backend must be running:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Check:

```bash
curl http://127.0.0.1:8000/health
```

Expected:

```json
{"status":"ok","model_loaded":true,"artifacts_dir":"artifacts"}
```

## Enable Twilio in backend

In your backend `.env`:

```env
ENABLE_TWILIO_WHATSAPP=true
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxx
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
```

For Twilio Sandbox, your receiving WhatsApp number must first join the sandbox.

## Run simulator

```bash
cd health_realtime_simulator
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
python simulate_wearable_stream.py
```

Set this in `.env`:

```env
SIM_USER_WHATSAPP=whatsapp:+91YOURNUMBER
```

## Emergency trigger

The final reading intentionally sends dangerous values:

- high heart rate
- low SpO2
- high blood pressure
- high glucose
- high temperature
- low HRV
- low sleep
- high stress
- irregular pulse events

The backend should return:

```json
"final_decision": "critical"
```

And if Twilio is configured correctly:

```json
"whatsapp_sent": true
```
