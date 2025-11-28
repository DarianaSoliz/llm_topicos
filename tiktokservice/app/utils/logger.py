import logging
import sys
from datetime import datetime


def setup_logger():
    """
    Configura el logger con soporte para emojis en Windows
    """
    # Forzar UTF-8 en Windows
    if sys.platform == "win32":
        # Reconfigurar stdout y stderr para UTF-8
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")

    # Handler para archivo (sin emojis)
    file_handler = logging.FileHandler("tiktok_publisher.log", encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler.setFormatter(file_formatter)

    # Handler para consola (con UTF-8)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    console_handler.setFormatter(console_formatter)

    # Configurar logger
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.INFO)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()


def log_tiktok_step(step: str, message: str, data: dict = None):
    """
    Log de pasos de TikTok (compatible con Windows)
    """
    emoji_map = {
        "init": "[INIT]",
        "upload": "[UPLOAD]",
        "status": "[STATUS]",
        "success": "[SUCCESS]",
        "error": "[ERROR]",
        "warning": "[WARNING]",
        "auth": "[AUTH]",
    }

    # Usar texto en lugar de emojis en Windows
    if sys.platform == "win32":
        prefix = emoji_map.get(step, "[TIKTOK]")
    else:
        emoji_map_unicode = {
            "init": "🔑",
            "upload": "📤",
            "status": "🔍",
            "success": "✅",
            "error": "❌",
            "warning": "⚠️",
            "auth": "📱",
        }
        prefix = emoji_map_unicode.get(step, "📱")

    log_msg = f"{prefix} [TIKTOK-{step. upper()}] {message}"

    if data:
        log_msg += f" | Data: {data}"

    # Usar print como fallback si logger falla
    try:
        logger.info(log_msg)
    except UnicodeEncodeError:
        print(log_msg)
