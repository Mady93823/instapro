from pyrogram import filters, Client as Mbot
from bot import PUBLIC, ADMIN_IDS

# Admin access control middleware
@Mbot.on_message(filters.incoming & filters.private, group=0)
async def check_access(client, message):
    """Check if user has access to the bot"""
    user_id = message.from_user.id
    
    # If public mode is enabled, everyone can use
    if PUBLIC:
        message.continue_propagation()
        return
    
    # If private mode, check if user is admin
    if user_id not in ADMIN_IDS:
        await message.reply_text(
            "⛔ **Bot is in Private Mode**\n\n"
            "This bot is currently restricted to authorized users only.\n"
            "Please contact the bot owner for access.",
            quote=True
        )
        message.stop_propagation()
        return
    
    # User is authorized, continue
    message.continue_propagation()
