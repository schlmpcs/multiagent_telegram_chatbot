import httpx
import re
from backend.config import settings
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

class TelegramService:
    def __init__(self):
        self.base_url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"

    def _clean_html(self, text: str) -> str:
        """
        Cleans HTML for Telegram by replacing unsupported tags with compatible ones
        or removing them while keeping content.
        """
        # Convert Markdown bold to HTML bold
        text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
        
        # Convert Markdown headers to bold
        text = re.sub(r'^#{1,6}\s+(.*)$', r'<b>\1</b>', text, flags=re.MULTILINE)
        
        # Replace list tags
        text = text.replace("<ul>", "").replace("</ul>", "")
        text = text.replace("<ol>", "").replace("</ol>", "")
        text = text.replace("<li>", "• ").replace("</li>", "\n")
        
        # Remove unsupported tags but keep content
        # Supported tags: b, strong, i, em, u, ins, s, strike, del, span, tg-spoiler, a, code, pre, blockquote, details, summary
        supported_tags = ["b", "strong", "i", "em", "u", "ins", "s", "strike", "del", "span", "tg-spoiler", "a", "code", "pre", "blockquote", "details", "summary"]
        
        # Regex to find all tags
        tag_re = re.compile(r"<(/?[a-zA-Z0-9]+)([^>]*)>")
        
        def tag_replacer(match):
            tag_name = match.group(1).lower()
            if tag_name.startswith("/"):
                # Closing tag
                if tag_name[1:] in supported_tags:
                    return match.group(0)
                return ""
            else:
                # Opening tag
                if tag_name in supported_tags:
                    return match.group(0)
                return ""
                
        return tag_re.sub(tag_replacer, text)

    async def send_message(self, chat_id: int, text: str, parse_mode: str = "Markdown"):
        """
        Send a message to a Telegram chat.
        """
        if parse_mode == "HTML":
            text = self._clean_html(text)
            
        if len(text) > 4000:
            text = text[:4000] + "... (message truncated)"

        url = f"{self.base_url}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                # Log full error body for debugging
                logger.error(f"Telegram API Error: {e.response.text}")
                
                if e.response.status_code == 400 and parse_mode:
                    logger.warning(f"Markdown parsing failed. Retrying as plain text.")
                    payload.pop("parse_mode", None)
                    try:
                        response = await client.post(url, json=payload)
                        response.raise_for_status()
                        return response.json()
                    except httpx.HTTPStatusError as retry_e:
                        logger.error(f"Error sending plain text fallback: {retry_e.response.text}")
                        return None
                    except Exception as retry_e:
                        logger.error(f"Error sending plain text fallback: {retry_e}")
                        return None
                else:
                    return None
            except Exception as e:
                logger.error(f"Error sending Telegram message: {e}")
                return None

    async def send_message_with_feedback(self, chat_id: int, text: str, message_id: str, parse_mode: str = "HTML"):
        """
        Send a message with like/dislike feedback buttons.
        """
        if parse_mode == "HTML":
            text = self._clean_html(text)

        if len(text) > 4000:
            text = text[:4000] + "... (message truncated)"

        url = f"{self.base_url}/sendMessage"
        
        # Create inline keyboard with feedback buttons
        reply_markup = {
            "inline_keyboard": [
                [
                    {"text": "👍 Helpful", "callback_data": f"feedback:like:{message_id}"},
                    {"text": "👎 Not Helpful", "callback_data": f"feedback:dislike:{message_id}"}
                ]
            ]
        }
        
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "reply_markup": reply_markup
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                logger.error(f"Telegram API Error: {e.response.text}")
                
                if e.response.status_code == 400 and parse_mode:
                    logger.warning(f"Parsing failed. Retrying as plain text.")
                    payload.pop("parse_mode", None)
                    try:
                        response = await client.post(url, json=payload)
                        response.raise_for_status()
                        return response.json()
                    except Exception as retry_e:
                        logger.error(f"Error sending plain text fallback: {retry_e}")
                        return None
                else:
                    return None
            except Exception as e:
                logger.error(f"Error sending Telegram message: {e}")
                return None

    async def send_followup_question(self, chat_id: int, message_id: str):
        """
        Send follow-up question when user clicks 'Not Helpful'.
        """
        url = f"{self.base_url}/sendMessage"
        
        # Create inline keyboard with improvement options
        # Callback data limit is 64 bytes. Using short codes:
        # fc = feedback_comment
        # w = wrong info, i = incomplete, a = wrong agent, o = other
        reply_markup = {
            "inline_keyboard": [
                [{"text": "❌ Wrong information", "callback_data": f"fc:w:{message_id}"}],
                [{"text": "📝 Incomplete answer", "callback_data": f"fc:i:{message_id}"}],
                [{"text": "🔀 Wrong agent", "callback_data": f"fc:a:{message_id}"}],
                [{"text": "💬 Other", "callback_data": f"fc:o:{message_id}"}]
            ]
        }
        
        payload = {
            "chat_id": chat_id,
            "text": "What could be improved?",
            "reply_markup": reply_markup
        }
        
        async with httpx.AsyncClient() as client:
            try:
                logger.info(f"Sending follow-up to {chat_id} with payload keys: {payload.keys()}") # DEBUG
                response = await client.post(url, json=payload)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Error sending follow-up question: {e}")
                if isinstance(e, httpx.HTTPStatusError):
                     logger.error(f"HTTP Error details: {e.response.text}") # DEBUG
                return None

    async def answer_callback_query(self, callback_query_id: str, text: str = "Thanks for your feedback!"):
        """
        Answer callback query to acknowledge button click and remove loading state.
        """
        url = f"{self.base_url}/answerCallbackQuery"
        payload = {
            "callback_query_id": callback_query_id,
            "text": text,
            "show_alert": False
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Error answering callback query: {e}")
                return None

    def verify_secret(self, secret_token: str) -> bool:
        return secret_token == settings.TELEGRAM_WEBHOOK_SECRET
