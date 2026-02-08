from pyrogram import filters, Client as Mbot
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from pyrogram.errors import FloodWait
import os, traceback, random, asyncio
from bot import LOG_GROUP, DUMP_GROUP, INSTA_USERNAME, INSTA_PASSWORD
import instaloader
import tempfile
import shutil

# Create instaloader instance with error suppression
import logging
logging.getLogger("instaloader").setLevel(logging.ERROR)  # Suppress warnings

L = instaloader.Instaloader(
    download_videos=True,
    download_video_thumbnails=False,
    download_geotags=False,
    download_comments=False,
    save_metadata=False,
    compress_json=False,
    post_metadata_txt_pattern='',
    quiet=True,
    fatal_status_codes=[400, 404],  # Only fail on real errors, not 403
    max_connection_attempts=2  # Allow one retry, but avoid long waits
)

# Try to login if credentials provided
if INSTA_USERNAME and INSTA_PASSWORD:
    try:
        L.login(INSTA_USERNAME, INSTA_PASSWORD)
        logging.info("Instagram login successful")
    except Exception as e:
        logging.warning(f"Instagram login failed: {e}")

# Profile link handler - must come before generic link handler
@Mbot.on_message(filters.regex(r'https?://(?:www\.)?instagram\.com/([a-zA-Z0-9._]+)/?(?:\?.*)?$') & filters.incoming)
async def profile_handler(Mbot, message):
    """Handle Instagram profile links and offer story download"""
    try:
        # Extract username from URL
        match = message.matches[0]
        username = match.group(1)
        
        # Remove query parameters for display
        clean_url = f"https://www.instagram.com/{username}/"
        
        # Create inline keyboard with story download button
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📖 Download Stories", callback_data=f"download_stories:{username}")]
        ])
        
        await message.reply_text(
            f"📱 **Instagram Profile Detected**\n\n"
            f"👤 Username: `{username}`\n"
            f"🔗 {clean_url}\n\n"
            f"Click the button below to download available stories:",
            reply_markup=keyboard
        )
    except Exception as e:
        if LOG_GROUP:
            await Mbot.send_message(LOG_GROUP, f"Profile handler error: {str(e)}\n{traceback.format_exc()}")

# Callback query handler for story download button
@Mbot.on_callback_query(filters.regex(r'^download_stories:'))
async def stories_callback(client, callback_query: CallbackQuery):
    """Handle story download button click"""
    try:
        # Extract username from callback data
        username = callback_query.data.split(':')[1]
        
        # Answer callback to remove loading state
        await callback_query.answer("Fetching stories...")
        
        # Edit message to show progress
        progress_msg = await callback_query.message.edit_text(
            f"🔍 **Checking stories for @{username}...**\n\n"
            f"Please wait, this may take a moment..."
        )
        
        # Download stories
        await download_user_stories(username, callback_query.message, progress_msg)
        
    except Exception as e:
        try:
            await callback_query.message.edit_text(
                f"❌ **Error**\n\n"
                f"Unable to process story download.\n"
                f"Error: {str(e)}"
            )
        except:
            pass
        if LOG_GROUP:
            await client.send_message(LOG_GROUP, f"Story callback error: {str(e)}\n{traceback.format_exc()}")

async def download_user_stories(username, original_message, progress_msg):
    """Download all available stories from a user with rate limiting"""
    temp_dir = None
   
    try:
        # Get user profile
        try:
            profile = instaloader.Profile.from_username(L.context, username)
        except instaloader.exceptions.QueryReturnedNotFoundException:
            await progress_msg.edit_text(
                f"❌ **User Not Found**\n\n"
                f"The username @{username} does not exist.\n"
                f"Please check the spelling and try again."
            )
            return
        except instaloader.exceptions.ConnectionException as e:
            # Catch rate limits immediately
            error_str = str(e).lower()
            if "429" in error_str or "too many requests" in error_str:
                await progress_msg.edit_text(
                    f"❌ **No Stories Available**\n\n"
                    f"Unable to check stories for @{username} at this time.\n\n"
                    f"This may be due to Instagram rate limiting.\n"
                    f"Please try again later."
                )
                return
            else:
                raise
        
        # Get stories
        stories = []
        try:
            for story in L.get_stories(userids=[profile.userid]):
                for item in story.get_items():
                    stories.append(item)
        except instaloader.exceptions.ConnectionException as e:
            # Catch rate limits for story fetching
            error_str = str(e).lower()
            if "429" in error_str or "too many requests" in error_str or "rate" in error_str:
                await progress_msg.edit_text(
                    f"❌ **No Stories Available**\n\n"
                    f"Unable to fetch stories from @{username} at this time.\n\n"
                    f"Please try again in a few minutes."
                )
                return
            elif "login" in error_str or "not authenticated" in error_str:
                await progress_msg.edit_text(
                    f"❌ **Login Required**\n\n"
                    f"Stories from @{username} require authentication.\n\n"
                    f"To download stories, add your Instagram credentials to `config.env`:\n"
                    f"```\nINSTA_USERNAME = \"your_username\"\nINSTA_PASSWORD = \"your_password\"\n```"
                )
                return
            else:
                # Unknown connection error - treat as no stories
                await progress_msg.edit_text(
                    f"❌ **No Stories Available**\n\n"
                    f"Unable to access stories from @{username}.\n\n"
                    f"The account may be private or stories may not be available."
                )
                return
        except Exception as e:
            error_msg = str(e).lower()
            if "login" in error_msg or "not authenticated" in error_msg:
                await progress_msg.edit_text(
                    f"❌ **Login Required**\n\n"
                    f"Stories from @{username} require authentication.\n\n"
                    f"To download stories, add your Instagram credentials to `config.env`:\n"
                    f"```\nINSTA_USERNAME = \"your_username\"\nINSTA_PASSWORD = \"your_password\"\n```"
                )
                return
            else:
                # Any other error - treat as no stories
                await progress_msg.edit_text(
                    f"❌ **No Stories Available**\n\n"
                    f"@{username} has no accessible stories right now."
                )
                return
        
        if not stories:
            await progress_msg.edit_text(
                f"❌ **No Stories Available**\n\n"
                f"@{username} has no active stories right now.\n\n"
                f"Remember: Stories expire after 24 hours!"
            )
            return
        
        # Limit to 10 stories for safety
        story_count = len(stories)
        stories = stories[:10]
        limited = story_count > 10
        
        # Update progress
        await progress_msg.edit_text(
            f"📊 **Found {story_count} {'story' if story_count == 1 else 'stories'}!**\n\n"
            f"⏳ Downloading {len(stories)} {'story' if len(stories) == 1 else 'stories'}...\n"
            f"{f'(Limited to 10 for safety)' if limited else ''}\n\n"
            f"This will take approximately {len(stories) * 3} seconds..."
        )
        
        # Create temp directory
        temp_dir = tempfile.mkdtemp()
        
        # Download and send each story
        successful = 0
        failed = 0
        
        for idx, story_item in enumerate(stories):
            try:
                # Download story
                L.download_storyitem(story_item, temp_dir)
                
                # Find the downloaded file
                files = [f for f in os.listdir(temp_dir) if f.endswith(('.jpg', '.jpeg', '.png', '.mp4', '.webm'))]
                
                if files:
                    file_path = os.path.join(temp_dir, files[0])
                    
                    try:
                        # Send based on file type with pretty caption
                        story_caption = (
                            f"📸 **Instagram Story**\n"
                            f"━━━━━━━━━━━━━━━━\n"
                            f"👤 From: **@{username}**\n"
                            f"📊 Story: **{idx + 1}** of **{len(stories)}**\n"
                            f"━━━━━━━━━━━━━━━━\n"
                            f"⏰ Expires in 24 hours"
                        )
                        
                        if file_path.endswith(('.mp4', '.webm')):
                            await original_message.reply_video(
                                file_path,
                                caption=story_caption
                            )
                        else:
                            await original_message.reply_photo(
                                file_path,
                                caption=story_caption
                            )
                        
                        successful += 1
                        
                    except FloodWait as fw:
                        # Handle Telegram rate limit
                        await asyncio.sleep(fw.value)
                        # Retry once
                        if file_path.endswith(('.mp4', '.webm')):
                            await original_message.reply_video(file_path, caption=f"📖 Story {idx + 1}/{len(stories)}")
                        else:
                            await original_message.reply_photo(file_path, caption=f"📖 Story {idx + 1}/{len(stories)}")
                        successful += 1
                    
                    # Clean up file
                    try:
                        os.remove(file_path)
                    except:
                        pass
                else:
                    failed += 1
                
                # Rate limiting delay (except for last item)
                if idx < len(stories) - 1:
                    await asyncio.sleep(3)  # 3 second delay between downloads
                    
            except Exception as e:
                failed += 1
                if LOG_GROUP:
                    await client.send_message(LOG_GROUP, f"Story download failed for item {idx}: {str(e)}")
        
        # Final status message
        if successful > 0:
            await progress_msg.edit_text(
                f"✅ **Download Complete!**\n\n"
                f"Successfully downloaded: {successful}/{len(stories)} stories\n"
                f"{'Failed: ' + str(failed) if failed > 0 else ''}\n\n"
                f"From: @{username}"
            )
        else:
            await progress_msg.edit_text(
                f"❌ **Download Failed**\n\n"
                f"Could not download any stories.\n"
                f"They may have expired or are not accessible."
            )
            
    except instaloader.exceptions.ProfileNotExistsException:
        await progress_msg.edit_text(
            f"❌ **User Not Found**\n\n"
            f"The username @{username} does not exist.\n"
            f"Please check the spelling and try again."
        )
    except instaloader.exceptions.PrivateProfileNotFollowedException:
        await progress_msg.edit_text(
            f"❌ **Private Account**\n\n"
            f"@{username} is a private account.\n\n"
            f"Stories from private accounts are not accessible."
        )
    except Exception as e:
        error_msg = str(e).lower()
        if "429" in error_msg or "rate" in error_msg:
            await progress_msg.edit_text(
                f"⏳ **Rate Limited**\n\n"
                f"Instagram has temporarily limited requests.\n\n"
                f"Please wait a few minutes and try again."
            )
        else:
            await progress_msg.edit_text(
                f"❌ **Error**\n\n"
                f"Unable to download stories from @{username}.\n\n"
                f"Error: {str(e)}"
            )
        if LOG_GROUP:
            await client.send_message(LOG_GROUP, f"Story download error: {str(e)}\n{traceback.format_exc()}")
    finally:
        # Cleanup temp directory
        if temp_dir and os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except:
                pass

# Post/Reel link handler - runs after profile handler

@Mbot.on_message(filters.regex(r'https?://.*instagram[^\s]+') & filters.incoming)
async def link_handler(Mbot, message):
    link = message.matches[0].group(0)
    temp_dir = None
    
    try:
        m = await message.reply_text("⏳ Downloading from Instagram...")
        
        # Clean the link - remove ALL query parameters for better reliability
        clean_link = link.split('?')[0].split('#')[0].rstrip('/')
        
        # Extract shortcode from URL
        shortcode = None
        if '/p/' in clean_link:
            shortcode = clean_link.split('/p/')[1].rstrip('/')
        elif '/reel/' in clean_link:
            shortcode = clean_link.split('/reel/')[1].rstrip('/')
        elif '/tv/' in clean_link:
            shortcode = clean_link.split('/tv/')[1].rstrip('/')
        
        if not shortcode:
            await m.edit("❌ Invalid Instagram link. Please send a post, reel, or IGTV link.")
            return
        
        try:
            # Create temporary directory
            temp_dir = tempfile.mkdtemp()
            L.dirname_pattern = temp_dir
            
            # Get post from shortcode
            try:
                post = instaloader.Post.from_shortcode(L.context, shortcode)
            except instaloader.exceptions.ConnectionException as e:
                # Check for rate limits
                error_str = str(e).lower()
                if "429" in error_str or "too many requests" in error_str:
                    await m.edit(
                        f"⏳ **Temporarily Unavailable**\n\n"
                        f"Instagram is rate limiting requests.\n"
                        f"Please try again in a few minutes."
                    )
                    return
                else:
                    raise
            
            # Download the post
            L.download_post(post, target='temp')
            
            # Find downloaded files
            files = []
            for file in os.listdir(temp_dir):
                file_path = os.path.join(temp_dir, file)
                if os.path.isfile(file_path):
                    # Check if it's a media file (not txt/json)
                    if file.endswith(('.jpg', '.jpeg', '.png', '.mp4', '.webm')):
                        files.append(file_path)
            
            if not files:
                await m.edit(
                    "❌ **Video/Post not available**\n\n"
                    "Possible reasons:\n"
                    "• The post may have been deleted\n"
                    "• The account might be private\n"
                    "• The post is not publicly accessible\n\n"
                    "Please check the link and try again."
                )
                return
            
            # Send media files
            dump_files = []
            for idx, file_path in enumerate(sorted(files)):
                try:
                    # Create pretty caption
                    media_type = "🎥 Video" if file_path.endswith(('.mp4', '.webm')) else "📸 Photo"
                    count_text = f" ({idx+1}/{len(files)})" if len(files) > 1 else ""
                    
                    pretty_caption = (
                        f"✨ **Instagram Download**{count_text}\n"
                        f"━━━━━━━━━━━━━━━━\n"
                        f"{media_type} from Instagram\n"
                        f"━━━━━━━━━━━━━━━━\n"
                        f"🔗 [View Original]({clean_link})\n\n"
                        f"💾 Downloaded via @InstaReelsdownbot"
                    )
                    
                    if file_path.endswith(('.mp4', '.webm')):
                        # Send as video
                        dump_file = await message.reply_video(
                            file_path,
                            caption=pretty_caption
                        )
                    else:
                        # Send as photo
                        dump_file = await message.reply_photo(
                            file_path,
                            caption=pretty_caption
                        )
                    
                    dump_files.append(dump_file)
                    await asyncio.sleep(0.5)  # Small delay between sends
                    
                except Exception as e:
                    if LOG_GROUP:
                        await Mbot.send_message(LOG_GROUP, f"Failed to send file {file_path}: {str(e)}")
            
            # Forward to dump group if configured
            if DUMP_GROUP and dump_files:
                for df in dump_files:
                    try:
                        await df.copy(DUMP_GROUP)
                    except:
                        pass
            
            await m.delete()
            
        except instaloader.exceptions.InstaloaderException as e:
            error_msg = str(e).lower()
            
            # User-friendly error messages
            if "login" in error_msg or "private" in error_msg:
                await m.edit(
                    "❌ **Account is Private**\n\n"
                    "This post is from a private account.\n"
                    "Please use a link from a public account."
                )
            elif "not found" in error_msg or "404" in error_msg:
                await m.edit(
                    "❌ **Post Not Found**\n\n"
                    "The post may have been deleted or the link is incorrect.\n"
                    "Please check the link and try again."
                )
            elif "500" in error_msg or "internal server" in error_msg:
                await m.edit(
                    "❌ **Video Not Available**\n\n"
                    "Possible reasons:\n"
                    "• The post may have been deleted\n"
                    "• The account might be private\n"
                    "• Instagram's server is having issues\n\n"
                    "Please try again later or check if the post is still accessible."
                )
            elif "429" in error_msg or "rate" in error_msg:
                await m.edit(
                    "⏳ **Too Many Requests**\n\n"
                    "Please wait a moment and try again.\n"
                    "Instagram has temporarily rate-limited us."
                )
            else:
                await m.edit(
                    "❌ **Download Failed**\n\n"
                    "Unable to download this post.\n"
                    "Please check if:\n"
                    "• The post is publicly accessible\n"
                    "• The account is not private\n"
                    "• The link is correct"
                )
            
            if LOG_GROUP:
                await Mbot.send_message(LOG_GROUP, f"Instagram Download Error:\n{str(e)}\nLink: {link}\nCleaned: {clean_link}")
                
        except Exception as e:
            error_msg = str(e).lower()
            
            # Check for common errors even in generic exceptions
            if "500" in error_msg or "internal server" in error_msg:
                await m.edit(
                    "❌ **Video Not Available**\n\n"
                    "The post may have been deleted or is not publicly accessible.\n"
                    "Please check:\n"
                    "• Is the account private?\n"
                    "• Is the post still available?\n"
                    "• Is the link correct?"
                )
            else:
                await m.edit(
                    "❌ **An error occurred**\n\n"
                    "Unable to process your request.\n"
                    "Please check if the post is publicly accessible."
                )
            
            if LOG_GROUP:
                await Mbot.send_message(LOG_GROUP, f"Instagram Error: {str(e)}\n{traceback.format_exc()}\nLink: {link}\nCleaned: {clean_link}")
    
    except Exception as e:
        try:
            await message.reply(
                "❌ **Something went wrong**\n\n"
                "Please try again or check if the link is valid."
            )
        except:
            pass
        if LOG_GROUP:
            await Mbot.send_message(LOG_GROUP, f"Instagram Handler Error: {str(e)}\n{traceback.format_exc()}")
    
    finally:
        # Cleanup temp directory
        if temp_dir and os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except:
                pass
