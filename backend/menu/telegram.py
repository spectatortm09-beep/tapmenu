import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send_telegram_message(chat_id: str, text: str) -> bool:
    """
    Отправляет сообщение в Telegram через Bot API.
    Если TELEGRAM_BOT_TOKEN не задан локально, логирует текст в консоль и возвращает True (demo_telegram=True).
    """
    token = settings.TELEGRAM_BOT_TOKEN
    if not token or not chat_id:
        print('\n' + '=' * 50)
        print('[DEMO TELEGRAM NOTIFICATION]')
        print(f'Chat ID: {chat_id or "не указан"}')
        print(text)
        print('=' * 50 + '\n')
        return True

    url = f'https://api.telegram.org/bot{token}/sendMessage'
    try:
        resp = requests.post(
            url,
            json={
                'chat_id': chat_id,
                'text': text,
                'parse_mode': 'HTML',
            },
            timeout=5,
        )
        resp.raise_for_status()
        return False
    except Exception as exc:
        logger.warning('Не удалось отправить уведомление в Telegram: %s', exc)
        return False
