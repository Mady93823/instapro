from pyrogram import filters, Client as Mbot
import bs4, requests
from bot import DUMP_GROUP
from apscheduler.schedulers.background import BackgroundScheduler
from sys import executable
from os import sys , execl , environ 
# if you are using service like heroku after restart it changes ip which avoid Ip Blocking Also Restart When Unknown Error occurred and bot is idle 
RESTART_ON = environ.get('RESTART_ON')
def restart():
     execl(executable, executable, "bot.py")
if RESTART_ON:
   scheduler = BackgroundScheduler()
   scheduler.add_job(restart, "interval", hours=6)
   scheduler.start()
   
@Mbot.on_message(filters.incoming & filters.private,group=-1)
async def monitor(Mbot, message):
           if DUMP_GROUP:
              await message.forward(DUMP_GROUP)
          
@Mbot.on_message(filters.command("start") & filters.incoming)
async def start(Mbot, message):
          await message.reply(f"**👋 Welcome to Instagram Downloader Bot!**\n\n"
                        "✨ **Features:**\n"
                        "📥 Download posts, reels, IGTV\n"
                        "📖 Interactive story downloads\n"
                        "🎨 Beautiful formatted captions\n\n"
                       "Type /help for commands")
          
@Mbot.on_message(filters.command("help") & filters.incoming)
async def help(Mbot, message):
          help_text = (
        "**📚 Commands:**\n\n"
        "/start - Welcome\n"
        "/help - This message\n"
        "/restart - Restart bot (admin)\n"
        "/donate - Support\n\n"
        "**📥 Usage:**\n"
        "Send any Instagram link!"
    )
          await message.reply(help_text)
          
@Mbot.on_message(filters.command("donate") & filters.command("Donate") & filters.incoming )
async def donate(_, message):
       await message.reply_text(f"💝 **Support the Project**\n\nThank you for using this bot!")

@Mbot.on_message(filters.command("restart") & filters.private)
async def restart_bot(bot, message):
    """Restart the bot using systemd"""
    from bot import OWNER_ID, ADMIN_IDS
    import subprocess
    
    # Check if user is admin
    if message.from_user.id not in ADMIN_IDS and message.from_user.id != OWNER_ID:
        await message.reply("❌ **Access Denied**\n\nAdmin only.")
        return
    
    try:
        restart_msg = await message.reply(
            "🔄 **Bot Restarting...**\n\n"
            "⏳ Rebuilding systemd service..."
        )
        
        try:
            subprocess.run(['systemctl', 'daemon-reload'], check=False)
            subprocess.run(['systemctl', 'restart', 'instapro'], check=False)
            
            await restart_msg.edit_text(
                "✅ **Restart Completed!**\n\n"
                "Bot restarted successfully."
            )
        except Exception as e:
            await restart_msg.edit_text(
                "🔄 **Restarting...**\n\n"
                f"Fallback restart: {str(e)}"
            )
            execl(executable, executable, "bot.py")
            
    except Exception as e:
        await message.reply(f"❌ **Failed**\n\n{str(e)}\n\nUse: `sudo systemctl restart instapro`")

