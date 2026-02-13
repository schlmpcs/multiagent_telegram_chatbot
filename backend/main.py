from fastapi import FastAPI, Depends, HTTPException, Request, BackgroundTasks
from backend.models.request_response import ChatRequest, ChatResponse, AgentType
from backend.dependencies import get_classifier, get_finance_agent, get_legal_agent, get_project_agent, get_telegram_service, get_feedback_service
from backend.utils.error_handling import global_exception_handler
from backend.config import settings
from backend.utils.logging_utils import setup_logger
import uuid
from backend.models.feedback import FeedbackEntry, MessageMetadata

logger = setup_logger(__name__)

from contextlib import asynccontextmanager
from backend.rag.pinecone_client import ensure_index_exists

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Warmup / Check index
    logger.info("Warming up...")
    ensure_index_exists()
    yield
    # Shutdown
    logger.info("Shutting down...")

app = FastAPI(title="Corporate Chatbot API", lifespan=lifespan)

app.add_exception_handler(Exception, global_exception_handler)

from backend.services.admin_logger import AdminLogger
admin_logger = AdminLogger()

@app.get("/admin/logs")
async def get_admin_logs(limit: int = 50):
    return admin_logger.get_logs(limit)

@app.post("/query", response_model=ChatResponse)
async def query_agent(
    request: ChatRequest,
    classifier=Depends(get_classifier),
    finance=Depends(get_finance_agent),
    legal=Depends(get_legal_agent),
    project=Depends(get_project_agent)
):
    agent_type = request.agent_type
    if not agent_type:
        agent_type = await classifier.classify(request.query)
    
    logger.info(f"Routing query to {agent_type}")
    
    if agent_type == AgentType.FINANCE:
        return await finance.process_request(request.query, request.session_id)
    elif agent_type == AgentType.LEGAL:
        return await legal.process_request(request.query, request.session_id)
    elif agent_type == AgentType.PROJECT:
        return await project.process_request(request.query, request.session_id)
    else:
        # Default to Project agent for general queries
        return await project.process_request(request.query, request.session_id)

@app.post("/telegram/webhook")
async def telegram_webhook(request: Request, background_tasks: BackgroundTasks, telegram_service=Depends(get_telegram_service)):
    # Verify secret
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if settings.TELEGRAM_WEBHOOK_SECRET and secret != settings.TELEGRAM_WEBHOOK_SECRET:
             raise HTTPException(status_code=403, detail="Invalid secret")

    data = await request.json()
    logger.info(f"Received webhook data keys: {list(data.keys())}")
    
    # Handle regular messages
    if "message" in data:
        message = data["message"]
        chat_id = message["chat"]["id"]
        chat_type = message["chat"]["type"]  # "private", "group", or "supergroup"
        text = message.get("text", "")
        
        logger.info(f"Processing message from chat {chat_id} (type: {chat_type})")
        
        if not text:
            logger.warning(f"Received message without text content. Message type: {message.get('content_type', 'unknown')}")
            return {"status": "ok"}
        
        if text:
            # Check if message is from a group
            if chat_type in ["group", "supergroup"]:
                # In groups, only respond if bot is mentioned
                entities = message.get("entities", [])
                bot_mentioned = False
                mention_text = ""
                
                # Check for @mention
                for entity in entities:
                    if entity["type"] == "mention":
                        # Extract the mention text
                        offset = entity["offset"]
                        length = entity["length"]
                        mention_text = text[offset:offset + length]
                        
                        # Get bot username (we'll use a helper method)
                        bot_username = f"@{settings.TELEGRAM_BOT_TOKEN.split(':')[0]}"  # This is not ideal
                        # Better: check if any entity is a mention and the text starts with @ and contains "bot"
                        if mention_text.lower().endswith("bot"):
                            bot_mentioned = True
                            break
                
                # Alternative: check if message contains bot username anywhere
                # This is more forgiving - responds if bot is mentioned anywhere in the text
                if not bot_mentioned:
                    # Simple check: does the message contain something like @...bot
                    import re
                    mention_pattern = r'@\w+bot\b'
                    if re.search(mention_pattern, text, re.IGNORECASE):
                        bot_mentioned = True
                        # Extract the mention
                        match = re.search(mention_pattern, text, re.IGNORECASE)
                        if match:
                            mention_text = match.group(0)
                
                if not bot_mentioned:
                    logger.info(f"Ignoring group message - bot not mentioned")
                    return {"status": "ok"}
                
                # Strip the mention from the text
                clean_text = text.replace(mention_text, "").strip()
                logger.info(f"Group mention detected. Original: '{text}', Cleaned: '{clean_text}'")
                text = clean_text
            
            # Process in background to return 200 OK to Telegram quickly
            background_tasks.add_task(process_telegram_message, chat_id, text)
    
    # Handle callback queries (button clicks)
    elif "callback_query" in data:
        logger.info(f"Received callback query: {data['callback_query'].get('data')}")
        # Route to callback handler
        background_tasks.add_task(handle_callback_query, data["callback_query"])
            
    return {"status": "ok"}


async def handle_callback_query(callback_query: dict):
    """Process callback query from button clicks"""
    from backend.dependencies import telegram_service, feedback_service
    
    logger.info(f"handle_callback_query called with: {callback_query.get('data')}")
    
    callback_query_id = callback_query["id"]
    chat_id = callback_query["message"]["chat"]["id"]
    callback_data = callback_query["data"]
    
    try:
        # Parse callback data
        parts = callback_data.split(":")
        logger.info(f"Parsed callback data: {parts}")
        
        if len(parts) < 3:
            logger.warning(f"Invalid callback data format: {callback_data}")
            await telegram_service.answer_callback_query(callback_query_id, "Invalid feedback data")
            return
        
        action = parts[0]
        logger.info(f"Callback action: {action}")
        
        if action == "feedback":
            # Handle like/dislike feedback
            rating = parts[1]  # "like" or "dislike"
            message_id = parts[2]
            logger.info(f"Processing {rating} feedback for message {message_id}")
            
            # Validate feedback
            is_valid, error_msg = feedback_service.validate_feedback(chat_id, message_id)
            if not is_valid:
                logger.warning(f"Feedback validation failed: {error_msg}")
                await telegram_service.answer_callback_query(callback_query_id, error_msg or "Invalid feedback")
                return
            
            # Get message metadata
            from backend.database import get_message_metadata
            metadata = get_message_metadata(message_id)
            
            if not metadata:
                logger.error(f"Message metadata not found for {message_id}")
                await telegram_service.answer_callback_query(callback_query_id, "Message not found")
                return
            
            logger.info(f"Found metadata for message {message_id}")
            
            if rating == "like":
                # Save positive feedback
                entry = FeedbackEntry(
                    query=metadata['query'],
                    answer=metadata['answer'],
                    agent_used=metadata['agent_used'],
                    rating="like",
                    chat_id=chat_id,
                    message_id=message_id,
                    sources=eval(metadata['sources']) if metadata['sources'] else []
                )
                success = feedback_service.save_feedback(entry)
                logger.info(f"Saved positive feedback: {success}")
                await telegram_service.answer_callback_query(callback_query_id, "Thanks for your positive feedback! 👍")
                
            elif rating == "dislike":
                # Save negative feedback (without comment yet)
                entry = FeedbackEntry(
                    query=metadata['query'],
                    answer=metadata['answer'],
                    agent_used=metadata['agent_used'],
                    rating="dislike",
                    chat_id=chat_id,
                    message_id=message_id,
                    sources=eval(metadata['sources']) if metadata['sources'] else []
                )
                success = feedback_service.save_feedback(entry)
                logger.info(f"Saved negative feedback result: {success}")
                
                # Send follow-up question
                logger.info(f"Attempting to send follow-up question to chat {chat_id} for message {message_id}")
                result = await telegram_service.send_followup_question(chat_id, message_id)
                logger.info(f"Follow-up question result: {result}")
                
                await telegram_service.answer_callback_query(callback_query_id, "Thanks for your feedback!")
        
        elif action == "feedback_comment" or action == "fc":
            # Handle follow-up comment
            code = parts[1]
            message_id = parts[2]
            
            # Map short codes to full text
            code_map = {
                "w": "Wrong information",
                "i": "Incomplete answer",
                "a": "Wrong agent",
                "o": "Other"
            }
            comment = code_map.get(code, code) # Use full text if mapped, else raw code
            
            logger.info(f"Processing comment '{comment}' for message {message_id}")
            
            # Update feedback with comment
            from backend.database import get_connection
            conn = get_connection()
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    UPDATE feedback_entries 
                    SET comment = ? 
                    WHERE message_id = ? AND chat_id = ?
                """, (comment, message_id, chat_id))
                conn.commit()
                logger.info(f"Updated feedback with comment")
                await telegram_service.answer_callback_query(callback_query_id, "Thank you for the details! 🙏")
            except Exception as e:
                logger.error(f"Error updating feedback comment: {e}")
                await telegram_service.answer_callback_query(callback_query_id, "Error saving comment")
            finally:
                conn.close()
    
    except Exception as e:
        logger.error(f"Error handling callback query: {e}", exc_info=True)
        await telegram_service.answer_callback_query(callback_query_id, "An error occurred")





async def process_telegram_message(chat_id: int, text: str):
    # This function needs to instantiate agents or use dependency injection manually
    # For simplicity, we import the singletons
    from backend.dependencies import classifier, finance_agent, legal_agent, project_agent, telegram_service, feedback_service
    
    try:
        # Handle /start command (robust check)
        if text and text.strip().lower().startswith("/start"):
            welcome_msg = (
                "👋 <b>Добро пожаловать в AVC Bot!</b>\n\n"
                "Я ваш интеллектуальный корпоративный ассистент. Я могу помочь с:\n\n"
                "💰 <b>Финансы:</b> Бюджеты, расходы, командировки\n"
                "⚖️ <b>Юристы:</b> Договоры, NDA, комплаенс\n"
                "🏗️ <b>Проекты:</b> Сроки, задачи, планы (MS Project)\n\n"
                "<i>Просто задайте мне вопрос!</i>"
            )
            await telegram_service.send_message(chat_id, welcome_msg, parse_mode="HTML")
            return

        # Generate unique message ID for feedback correlation
        message_id = str(uuid.uuid4())
        
        # Classify
        agent_type = await classifier.classify(text)
        
        # Process
        response = None
        session_id = str(chat_id)
        
        if agent_type == AgentType.FINANCE:
            response = await finance_agent.process_request(text, session_id)
        elif agent_type == AgentType.LEGAL:
            response = await legal_agent.process_request(text, session_id)
        elif agent_type == AgentType.PROJECT:
            response = await project_agent.process_request(text, session_id)
        else:
            response = await project_agent.process_request(text, session_id)
        
        # Store message metadata for feedback correlation
        metadata = MessageMetadata(
            message_id=message_id,
            chat_id=chat_id,
            query=text,
            answer=response.answer,
            agent_used=response.agent_used,
            sources=[{"title": s.title, "url": s.url or ""} for s in response.sources]
        )
        feedback_service.save_message_metadata(metadata)
            
        # Format for Telegram (Using HTML for stability)
        msg = f"<b>{response.agent_used.upper()} AGENT</b>\n\n{response.answer}\n\n<b>Sources:</b>"
        for i, source in enumerate(response.sources):
            # Escape HTML special chars in source titles just in case
            safe_title = source.title.replace("<", "&lt;").replace(">", "&gt;").replace("&", "&amp;")
            msg += f"\n{i+1}. {safe_title}"
            if source.url:
                msg += f" <a href='{source.url}'>[Link]</a>"
        
        # Send message with feedback buttons
        await telegram_service.send_message_with_feedback(chat_id, msg, message_id, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Error processing Telegram message: {e}")
        await telegram_service.send_message(chat_id, "Sorry, I encountered an error.")


@app.get("/admin/feedback/stats")
async def get_feedback_stats(
    days: int = 7,
    agent: str = None,
    feedback_service=Depends(get_feedback_service)
):
    """Get aggregated feedback statistics"""
    stats = feedback_service.get_feedback_stats(days=days, agent=agent)
    return stats


@app.get("/admin/feedback/recent")
async def get_recent_feedback(
    limit: int = 50,
    feedback_service=Depends(get_feedback_service)
):
    """Get recent feedback entries"""
    feedback = feedback_service.get_recent_feedback(limit=limit)
    return {"feedback": feedback}


@app.get("/admin/feedback/patterns")
async def get_feedback_patterns(feedback_service=Depends(get_feedback_service)):
    """Get common negative feedback patterns"""
    patterns = feedback_service.get_negative_feedback_patterns()
    suggestions = feedback_service.get_improvement_suggestions()
    return {
        "patterns": patterns,
        "suggestions": suggestions
    }


@app.get("/admin/feedback/export")
async def export_feedback(
    rating: str = None,
    feedback_service=Depends(get_feedback_service)
):
    """Export feedback data for RLHF training"""
    data = feedback_service.export_for_training(rating=rating)
    return {"training_data": data, "count": len(data)}
