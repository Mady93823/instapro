# VPS Deployment Guide

## Quick Setup

### 1. Clone & Setup
```bash
cd /home
git clone https://github.com/Mady93823/instapro.git instapro
cd instapro
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure
```bash
cp config.env.example config.env
nano config.env
```

Add your credentials (required):
- BOT_TOKEN
- API_ID
- API_HASH
- OWNER_ID

### 3. Install Service
```bash
sudo cp instapro.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable instapro
sudo systemctl start instapro
```

### 4. Check Status
```bash
sudo systemctl status instapro
sudo journalctl -u instapro -f
```

## Management

**Restart:** `sudo systemctl restart instapro` or use `/restart` in bot  
**Stop:** `sudo systemctl stop instapro`  
**Logs:** `sudo journalctl -u instapro -f`

## Updates

```bash
cd /home/instapro
git pull
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart instapro
```

Done! 🚀
