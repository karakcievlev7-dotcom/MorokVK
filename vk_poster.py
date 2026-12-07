import os
import asyncio
import logging
from aiogram import Bot
import vk_api
import aiohttp

logging.basicConfig(level=logging.INFO)

TGM_TOKEN = os.getenv("TGM_TOKEN")
TGM_ID = os.getenv("TGM_ID")
VK_TOKEN = os.getenv("VK_TOKEN")
VK_GROUP_ID = os.getenv("VK_GROUP_ID")

vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
bot = Bot(token=TGM_TOKEN)

LAST_POST_FILE = "vk_last_post.txt"

def get_last_post_id():
    if os.path.exists(LAST_POST_FILE):
        with open(LAST_POST_FILE, "r") as f:
            return int(f.read().strip())
    return 0

def save_last_post_id(post_id):
    with open(LAST_POST_FILE, "w") as f:
        f.write(str(post_id))

async def main():
    try:
        chat_id = int(TGM_ID) if TGM_ID.startswith('-') else TGM_ID
        
        # Правильный метод получения последнего сообщения в aiogram 3.x
        # Мы просим просто получить информацию о чате и последнем сообщении
        # Но так как напрямую историю не получить, используем метод get_chat
        # и берем последнее сообщение через get_updates (если бот админ)
        
        # Простой и рабочий способ: получаем обновления (updates) 
        # и ищем последнее сообщение из нашего канала
        updates = await bot.get_updates(limit=10, allowed_updates=["channel_post"])
        
        last_message = None
        for update in reversed(updates):
            if update.channel_post and str(update.channel_post.chat.id) == str(chat_id):
                last_message = update.channel_post
                break

        if not last_message:
            logging.info("Нет новых постов в обновлениях.")
            return

        # Проверяем, не отправляли ли мы уже этот пост
        last_sent_id = get_last_post_id()
        if last_message.message_id <= last_sent_id:
            logging.info("Новых постов нет.")
            return

        logging.info(f"Найден новый пост: {last_message.message_id}")
        
        text = last_message.text or last_message.caption or ""
        attachment = None

        if last_message.photo:
            photo_id = last_message.photo[-1].file_id
            file_info = await bot.get_file(photo_id)
            photo_url = f"https://api.telegram.org/file/bot{TGM_TOKEN}/{file_info.file_path}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(photo_url) as resp:
                    if resp.status == 200:
                        photo_data = await resp.read()
                        with open("temp_vk.jpg", "wb") as f:
                            f.write(photo_data)
                        
                        upload = vk_api.VkUpload(vk_session)
                        photo = upload.photo_wall("temp_vk.jpg", group_id=VK_GROUP_ID)
                        os.remove("temp_vk.jpg")
                        attachment = f"photo{photo[0]['owner_id']}_{photo[0]['id']}"

        vk.wall.post(
            owner_id=f"-{VK_GROUP_ID}", 
            from_group=1, 
            message=text,
            attachments=attachment if attachment else ""
        )
        
        logging.info("Пост успешно опубликован в ВК!")
        save_last_post_id(last_message.message_id)
        
    except Exception as e:
        logging.error(f"Ошибка: {e}")

if __name__ == "__main__":
    asyncio.run(main())
