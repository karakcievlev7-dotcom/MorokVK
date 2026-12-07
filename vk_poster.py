import os
import asyncio
import logging
from pyrogram import Client
import vk_api
import aiohttp

logging.basicConfig(level=logging.INFO)

TGM_TOKEN = os.getenv("TGM_TOKEN")
TGM_ID = os.getenv("TGM_ID")
VK_TOKEN = os.getenv("VK_TOKEN")
VK_GROUP_ID = os.getenv("VK_GROUP_ID")

vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()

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
        # Создаем клиент Pyrogram (работает с токеном бота)
        app = Client(
            "bot_session",
            bot_token=TGM_TOKEN,
            api_id=12345, # Фиктивные данные, для ботов не нужны
            api_hash="0123456789abcdef0123456789abcdef"
        )
        
        await app.start()
        
        # Получаем последнее сообщение из канала
        # TGM_ID должен быть числом (например, -1002307894054)
        chat_id = int(TGM_ID) if TGM_ID.startswith('-') else TGM_ID
        messages = await app.get_chat_history(chat_id, limit=1)
        
        if not messages:
            logging.info("В канале нет сообщений.")
            await app.stop()
            return

        last_message = messages[0]
        
        # Проверяем, не отправляли ли мы уже этот пост
        last_sent_id = get_last_post_id()
        if last_message.id <= last_sent_id:
            logging.info("Новых постов нет.")
            await app.stop()
            return

        logging.info(f"Найден новый пост: {last_message.id}")
        
        text = last_message.text or last_message.caption or ""
        attachment = None

        # Если есть фото, скачиваем и загружаем в ВК
        if last_message.photo:
            photo_path = await app.download_media(last_message, file="temp_vk.jpg")
            if photo_path:
                upload = vk_api.VkUpload(vk_session)
                photo = upload.photo_wall(photo_path, group_id=VK_GROUP_ID)
                os.remove(photo_path)
                attachment = f"photo{photo[0]['owner_id']}_{photo[0]['id']}"

        # Публикуем в ВК
        vk.wall.post(
            owner_id=f"-{VK_GROUP_ID}", 
            from_group=1, 
            message=text,
            attachments=attachment if attachment else ""
        )
        
        logging.info("Пост успешно опубликован в ВК!")
        save_last_post_id(last_message.id)
        
        await app.stop()
        
    except Exception as e:
        logging.error(f"Ошибка: {e}")

if __name__ == "__main__":
    asyncio.run(main())
