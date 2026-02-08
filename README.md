# Instagram Media Downloader Bot 🚀

A powerful Telegram bot for downloading Instagram posts, reels, stories, and more with interactive features and smart rate limiting.

## ✨ Features

- 📥 Download Instagram posts, reels, IGTV, and carousels
- 📖 **Interactive story download** with profile button
- 🎨 **Beautiful formatted captions** with emojis
- 🔒 Access control (public/private mode)
- ⚡ Smart rate limiting for Instagram & Telegram
- 🛡️ Automatic link cleaning
- 🎯 User-friendly error messages
- 🔄 Auto-restart mechanism

## 🚀 Quick Start (VPS Deployment)

### 1. Clone Repository

```bash
cd /home
git clone https://github.com/Mady93823/instapro.git instapro
cd instapro
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Bot

```bash
cp config.env.example config.env
nano config.env
```

**Required Configuration:**
```env
BOT_TOKEN = "your_bot_token"  # From @BotFather
API_ID = "your_api_id"        # From my.telegram.org
API_HASH = "your_api_hash"    # From my.telegram.org
OWNER_ID = "your_user_id"     # From @MissRose_bot

# Optional but recommended
INSTA_USERNAME = ""           # For stories
INSTA_PASSWORD = ""           # For stories
LOG_GROUP = ""                # For error logs
```

### 4. Setup Systemd Service

```bash
sudo nano /etc/systemd/system/instapro.service
```

**Service configuration:**
```ini
[Unit]
Description=Instagram Downloader Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/instapro
ExecStart=/home/instapro/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Enable and start:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable instapro
sudo systemctl start instapro
sudo systemctl status instapro
```

## 📋 Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message and feature list |
| `/help` | Show all available commands |
| `/restart` | Restart the bot (systemd rebuild) |
| `/donate` | Support the project |

## 🎯 Usage Examples

### Download Posts/Reels
Simply send any Instagram link:
```
https://www.instagram.com/reel/xxxxx/
https://www.instagram.com/p/xxxxx/
```

### Download Stories
Send a profile link and click the button:
```
https://www.instagram.com/username/
```
Click: **📖 Download Stories**

## 🔧 Systemd Management

```bash
# Check status
sudo systemctl status instapro

# View logs
sudo journalctl -u instapro -f

# Restart
sudo systemctl restart instapro

# Stop
sudo systemctl stop instapro
```

## 📊 Access Control

**Private Mode** (default):
```env
PUBLIC = "0"
ADMIN_IDS = "123456789,987654321"
```

**Public Mode:**
```env
PUBLIC = "1"
```

## 🛡️ Rate Limiting

The bot implements smart rate limiting:
- **Instagram**: 3-second delays between story downloads
- **Telegram**: Auto-retry on FloodWait
- **Story limit**: Max 10 stories per request

## 🔒 Security

- All credentials stored in `config.env` (gitignored)
- Session files excluded from git
- Optional Instagram login for authenticated requests

## 📝 License

MIT License - Feel free to use and modify!

## 🙏 Credits

Built with:
- [Pyrogram](https://docs.pyrogram.org/) - Telegram MTProto API framework
- [Instaloader](https://instaloader.github.io/) - Instagram content downloader

---

**⭐ Star this repo if you found it useful!**
