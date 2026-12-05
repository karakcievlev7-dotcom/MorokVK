import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
import vk_api
import aiohttp

# Настройка логирования (чтобы видеть, что происходит в GitHub Actions)
logging.basicConfig(level=logging.INFO)

# Получаем токены из секретов GitHub
TGM_TOKEN = os.getenv("TGM_TOKEN")
TGM_ID = os.getenv("TGM_ID")
VK_TOKEN = os.getenv("VK_TOKEN")
VK_GROUP_ID = os.getenv("VK_GROUP_ID")

bot = Bot(token=TGM_TOKEN)
dp = Dispatcher()
vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()

# Файл для хранения ID последнего поста, чтобы не было дублей
LAST_POST_FILE = "last_post.txt"

def get_last_post_id():
    if os.path.exists(LAST_POST_FILE):
        with open(LAST_POST_FILE, "r") as f:
            return int(f.read().strip())
    return 0

def save_last_post_id(post_id):
    with open(LAST_POST_FILE, "w") as f:
        f.write(str(post_id))

async def upload_photo_to_vk(photo_url):
    # Скачиваем фото из ТГ и загружаем в ВК
    async with aiohttp.ClientSession() as session:
        async with session.get(photo_url) as resp:
            if resp.status == 200:
                photo_data = await resp.read()
                # Сохраняем временно
                with open("temp.jpg", "wb") as f:
                    f.write(photo_data)
                
                upload = vk_api.VkUpload(vk_session)
                photo = upload.photo_wall("temp.jpg", group_id=VK_GROUP_ID)
                os.remove("temp.jpg")
                return f"photo{photo[0]['owner_id']}_{photo[0]['id']}"
    return None

@dp.channel_post()
async def handle_channel_post(message: types.Message):
    # Проверяем, что пост из нужного канала
    if str(message.chat.id) != str(TGM_ID) and message.chat.username != str(TGM_ID).replace('@', ''):
        return

    last_id = get_last_post_id()
    if message.message_id <= last_id:
        return

    logging.info(f"Новый пост в ТГ: {message.message_id}")
    
    text = message.text or message.caption or ""
    attachment = None

    # Если есть фото, загружаем его
    if message.photo:
        photo_id = message.photo[-1].file_id
        file_info = await bot.get_file(photo_id)
        photo_url = f"https://api.telegram.org/file/bot{TGM_TOKEN}/{file_info.file_path}"
        attachment = await upload_photo_to_vk(photo_url)

    try:
        vk.wall.post(
            owner_id=f"-{VK_GROUP_ID}", 
            from_group=1, 
            message=text,
            attachments=attachment if attachment else ""
        )
        logging.info("Пост успешно отправлен в ВК!")
        save_last_post_id(message.message_id)
    except Exception as e:
        logging.error(f"Ошибка при отправке в ВК: {e}")

async def main():
    logging.info("Бот запущен и слушает канал...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
