#https://t.me/Masterolic
from pyrogram import filters, Client 
import bs4, requests, logging 
from os import environ,cpu_count
from dotenv import load_dotenv
import multiprocessing 
load_dotenv("config.env")
API_ID=int(environ['API_ID'])
API_HASH=environ['API_HASH']
BOT_TOKEN=environ['BOT_TOKEN']
LOG_GROUP=environ.get('LOG_GROUP',"")
DUMP_GROUP=environ.get('DUMP_GROUP',"")
OWNER_ID_STR=environ.get('OWNER_ID', "").strip()
OWNER_ID=int(OWNER_ID_STR) if OWNER_ID_STR else 0
# Access control
PUBLIC=environ.get('PUBLIC', '0') == '1'
ADMIN_IDS_STR=environ.get('ADMIN_IDS', '')
ADMIN_IDS = [int(x.strip()) for x in ADMIN_IDS_STR.split(',') if x.strip()]
if OWNER_ID and OWNER_ID not in ADMIN_IDS:
    ADMIN_IDS.append(OWNER_ID)
# Instagram login (optional - for stories)
INSTA_USERNAME=environ.get('INSTA_USERNAME', '').strip()
INSTA_PASSWORD=environ.get('INSTA_PASSWORD', '').strip()
logging.getLogger("pyrogram").setLevel(logging.WARNING)
LOGGER = logging.getLogger(__name__)
if LOG_GROUP and LOG_GROUP.strip():
   LOG_GROUP=int(LOG_GROUP)
else:
   LOG_GROUP=None
if DUMP_GROUP and DUMP_GROUP.strip():
   DUMP_GROUP=int(DUMP_GROUP)
else:
   DUMP_GROUP=None
Mbot=Client(name="instabot",
            api_id=API_ID,
            api_hash=API_HASH,
            bot_token=BOT_TOKEN,
            plugins=dict(root="plugins"),
            workers=64,
            sleep_threshold=22)
if __name__ == '__main__':
    print (" Insta-DL Bot started  running...")
    num_workers = cpu_count()
    pool = multiprocessing.Pool(processes=num_workers)
    Mbot.run()
    pool.close()
    pool.join()
