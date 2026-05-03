import os
import logging
import re
import httpx
from dotenv import load_dotenv
from telegram import Update, MessageEntity
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters

# Load environment variables
load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
LINKWARDEN_URL = os.getenv("LINKWARDEN_URL", "https://cloud.linkwarden.app").rstrip("/")
LINKWARDEN_TOKEN = os.getenv("LINKWARDEN_TOKEN")
COLLECTION_ID = os.getenv("LINKWARDEN_COLLECTION_ID")

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def check_link_exists(url: str) -> bool:
    """Checks if a URL already exists in Linkwarden."""
    api_url = f"{LINKWARDEN_URL}/api/v1/search"
    headers = {
        "Authorization": f"Bearer {LINKWARDEN_TOKEN}",
    }
    params = {"searchQueryString": f'url:"{url}"'}

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(api_url, params=params, headers=headers)
            if response.status_code == 200:
                data = response.json()
                # Check if there are any results in the 'links' list
                return len(data.get("links", [])) > 0
            else:
                logger.error(f"Search failed for {url}: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"Error searching Linkwarden for {url}: {e}")
            return False

async def save_to_linkwarden(url: str) -> tuple:
    """
    Sends a link to the Linkwarden API.
    Returns: (status, details)
    """
    # First, check if it already exists
    if await check_link_exists(url):
        return "exists", None

    api_url = f"{LINKWARDEN_URL}/api/v1/links"
    headers = {
        "Authorization": f"Bearer {LINKWARDEN_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {"url": url}
    # Get collection ID from environment inside the function to be sure
    coll_id = os.getenv("LINKWARDEN_COLLECTION_ID")
    if coll_id:
        try:
            # Trying both formats for better compatibility
            coll_int = int(coll_id)
            payload["collectionId"] = coll_int
            payload["collection"] = {"id": coll_int}
        except ValueError:
            logger.warning(f"Invalid LINKWARDEN_COLLECTION_ID: {coll_id}. Using default.")

    logger.info(f"Enviando para Linkwarden: {payload}")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(api_url, json=payload, headers=headers)
            
            # 1. Success
            if response.status_code in (200, 201):
                return "success", None
            
            # 2. Duplicate (Check status code 409 or message)
            error_data = {}
            try:
                error_data = response.json()
            except:
                pass
                
            error_msg = str(error_data.get("response", response.text)).lower()
            
            if response.status_code == 409 or "already exists" in error_msg:
                return "exists", None
                
            # 3. Real Error
            logger.error(f"Failed to save {url}: {response.status_code} - {response.text}")
            return "error", f"{response.status_code}: {error_msg[:100]}"
        except Exception as e:
            logger.error(f"Error connecting to Linkwarden for {url}: {e}")
            return "error", str(e)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sends a welcome message with configuration info."""
    coll_id = os.getenv("LINKWARDEN_COLLECTION_ID")
    coll_info = f"📁 Salvando na Coleção ID: `{coll_id}`" if coll_id else "📁 Salvando em: `Unorganized`"
    
    await update.message.reply_text(
        f"👋 Olá! Eu sou o **WardenBot**.\n\n"
        f"{coll_info}\n\n"
        "Me mande links (um ou vários) e eu os salvarei para você!\n"
        "Você também pode enviar mensagens com texto e links misturados.",
        parse_mode="Markdown"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Processes incoming messages to extract and save links."""
    text = update.message.text
    if not text:
        return

    # Extract links using Telegram's built-in entities
    entities = update.message.entities
    urls = []

    if entities:
        for entity in entities:
            if entity.type == MessageEntity.URL:
                urls.append(text[entity.offset:entity.offset + entity.length])
            elif entity.type == MessageEntity.TEXT_LINK:
                urls.append(entity.url)

    # Fallback/Additional regex for URLs not caught by entities
    # This matches common URL patterns
    regex_urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text)
    for r_url in regex_urls:
        if r_url not in urls:
            urls.append(r_url)

    if not urls:
        # Check if the text itself looks like a URL even without protocol
        simple_url_match = re.search(r'[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/\S*)?', text)
        if simple_url_match:
            candidate = simple_url_match.group(0)
            if not candidate.startswith('http'):
                candidate = "https://" + candidate
            urls.append(candidate)

    if not urls:
        await update.message.reply_text("🧐 Não encontrei nenhum link nessa mensagem.")
        return

    # Remove duplicates
    unique_urls = list(set(urls))
    
    status_msg = await update.message.reply_text(f"⏳ Processando {len(unique_urls)} link(s)...")
    
    results = []
    for url in unique_urls:
        status, details = await save_to_linkwarden(url)
        results.append((url, status, details))

    # Construct response
    successes = [url for url, s, d in results if s == "success"]
    duplicates = [url for url, s, d in results if s == "exists"]
    errors = [(url, d) for url, s, d in results if s == "error"]
    
    parts = []
    if successes:
        parts.append(f"✅ {len(successes)} link(s) salvos.")
    
    if duplicates:
        if len(duplicates) == 1:
            parts.append(f"ℹ️ O link {duplicates[0]} já existe no Linkwarden.")
        else:
            parts.append(f"ℹ️ {len(duplicates)} links já existiam.")
    
    if errors:
        parts.append(f"❌ {len(errors)} link(s) falharam:")
        for url, detail in errors:
            parts.append(f"  • {url}: {detail}")
    
    response_text = "\n".join(parts) if parts else "🤷‍♂️ Nada aconteceu."
    
    await status_msg.edit_text(response_text, disable_web_page_preview=True)

if __name__ == '__main__':
    if not TELEGRAM_TOKEN or not LINKWARDEN_TOKEN:
        print("❌ Erro: TELEGRAM_TOKEN e LINKWARDEN_TOKEN devem estar configurados no arquivo .env")
        exit(1)

    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    start_handler = CommandHandler('start', start)
    msg_handler = MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message)
    
    application.add_handler(start_handler)
    application.add_handler(msg_handler)
    
    print(f"🚀 Bot iniciado e aguardando mensagens...")
    if COLLECTION_ID:
        print(f"📁 Usando Coleção ID: {COLLECTION_ID}")
    else:
        print("📁 Nenhuma coleção definida. Usando 'Unorganized'.")
    application.run_polling()
