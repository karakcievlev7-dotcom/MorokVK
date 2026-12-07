import os
import asyncio
import logging
from telethon import TelegramClient
import vk_api
import aiohttp

logging.basicConfig(level=logging.INFO)

# Для Telethon нужны api_id и api_hash (их можно получить на my.telegram.org)
# Но мы используем токен бота, поэтому создаем клиент от имени бота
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
        # Создаем клиент Telethon (работает от имени бота)
        # В качестве api_id и api_hash используем заглушки, 
        # так как для ботов они не нужны в новых версиях Telethon
        client = TelegramClient('bot_session', api_id=1, api_hash='b')
        await client.start(bot_token=TGM_TOKEN)
        
        # Получаем последнее сообщение из канала
        # TGM_ID может быть строкой (-100...), Telethon это понимает
        messages = await client.get_messages(TGM_ID, limit=1)
        
        if not messages:
            logging.info("В канале нет сообщений.")
            await client.disconnect()
            return

        last_message = messages[0]
        
        # Проверяем, не отправляли ли мы уже этот пост
        last_sent_id = get_last_post_id()
        if last_message.id <= last_sent_id:
            logging.info("Новых постов нет.")
            await client.disconnect()
            return

        logging.info(f"Найден новый пост: {last_message.id}")
        
        text = last_message.text or last_message.caption or ""
        attachment = None

        # Если есть фото, скачиваем и загружаем в ВК
        if last_message.photo:
            # Скачиваем фото во временный файл
            photo_path = await client.download_media(last_message, file="temp_vk.jpg")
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
        
        await client.disconnect()
        
    except Exception as e:
        logging.error(f"Ошибка: {e}")

if __name__ == "__main__":
    asyncio.run(main())
