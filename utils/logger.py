"""
Centralized logging configuration for the Polar BLE Monitor
Provides colorized console output and optional file logging
"""

import logging
import sys
from datetime import datetime
from typing import Optional

try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False
    # Fallback if colorama not installed
    class Fore:
        RED = GREEN = YELLOW = BLUE = CYAN = WHITE = MAGENTA = ""
    class Style:
        BRIGHT = RESET_ALL = ""

from config import settings


class ColoredFormatter(logging.Formatter):
    """Custom formatter that adds colors to log levels"""
    
    LEVEL_COLORS = {
        logging.DEBUG: Fore.CYAN,
        logging.INFO: Fore.GREEN,
        logging.WARNING: Fore.YELLOW,
        logging.ERROR: Fore.RED,
        logging.CRITICAL: Fore.MAGENTA + Style.BRIGHT,
    }
    
    def __init__(self, fmt: str, datefmt: str, use_colors: bool = True):
        super().__init__(fmt, datefmt)
        self.use_colors = use_colors and COLORAMA_AVAILABLE and settings.COLORIZE_OUTPUT
    
    def format(self, record: logging.LogRecord) -> str:
        if self.use_colors:
            levelname = record.levelname
            if record.levelno in self.LEVEL_COLORS:
                colored_levelname = (
                    f"{self.LEVEL_COLORS[record.levelno]}{levelname}{Style.RESET_ALL}"
                )
                record.levelname = colored_levelname
        return super().format(record)


def setup_logger(name: str = "PolarMonitor") -> logging.Logger:
    """
    Set up and configure logger with console and optional file handlers
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Console handler with colors
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, settings.LOG_LEVEL))
    console_formatter = ColoredFormatter(
        fmt=settings.LOG_FORMAT,
        datefmt=settings.LOG_DATE_FORMAT,
        use_colors=True
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if settings.LOG_TO_FILE:
        file_handler = logging.FileHandler(settings.LOG_FILE_PATH, mode='a')
        file_handler.setLevel(logging.DEBUG)  # Always log everything to file
        file_formatter = logging.Formatter(
            fmt=settings.LOG_FORMAT,
            datefmt=settings.LOG_DATE_FORMAT
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    
    return logger


def log_separator(logger: logging.Logger, char: str = "=", length: int = 80):
    """Log a visual separator line"""
    logger.info(char * length)


def log_header(logger: logging.Logger, text: str, char: str = "="):
    """Log a formatted header"""
    length = 80
    logger.info(char * length)
    logger.info(f"{text:^{length}}")
    logger.info(char * length)


def log_dict(logger: logging.Logger, title: str, data: dict, level: int = logging.INFO):
    """Log a dictionary in a readable format"""
    logger.log(level, f"{title}:")
    for key, value in data.items():
        logger.log(level, f"  {key}: {value}")


def get_timestamp() -> str:
    """Get formatted timestamp string"""
    return datetime.now().strftime(settings.LOG_DATE_FORMAT)


# Create default logger instance
default_logger = setup_logger()
