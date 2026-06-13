"""
Configuration module for TaskFlow AI application.
Contains all constants, themes, fonts, and environment settings.
"""

import os
import customtkinter as ctk
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure CustomTkinter appearance
ctk.set_appearance_mode("system")  # Auto-detect system theme
ctk.set_default_color_theme("blue")

class UIColors:
    """Modern color palette inspired by Notion/Linear"""
    
    # Light theme colors
    LIGHT = {
        'primary': '#6366f1',      # Indigo primary
        'primary_hover': '#4f46e5', # Darker indigo
        'secondary': '#f1f5f9',    # Light gray
        'background': '#ffffff',    # Pure white
        'surface': '#f8fafc',      # Off-white surface
        'border': '#e2e8f0',       # Light border
        'text_primary': '#0f172a',  # Dark text
        'text_secondary': '#64748b', # Gray text
        'text_input': '#111827',   # Darker text for better visibility
        'placeholder': '#9ca3af',  # Placeholder text
        'success': '#10b981',      # Green
        'warning': '#f59e0b',      # Amber
        'error': '#ef4444',        # Red
        'sidebar': '#fafbfc',      # Sidebar background
        'card': '#ffffff',         # Card background
        'accent': '#8b5cf6',       # Purple accent
        'input_bg': '#f1f5f9',     # Input background (more visible)
        'input_border': '#64748b', # Input border (more visible)
    }

    # Dark theme colors
    DARK = {
        'primary': '#6366f1',      # Indigo primary
        'primary_hover': '#7c3aed', # Purple hover
        'secondary': '#1e293b',    # Dark gray
        'background': '#0f172a',    # Dark background
        'surface': '#1e293b',      # Dark surface
        'border': '#334155',       # Dark border
        'text_primary': '#f1f5f9',  # Light text
        'text_secondary': '#94a3b8', # Gray text
        'text_input': '#f8fafc',   # Light text for inputs
        'placeholder': '#6b7280',  # Placeholder text
        'success': '#10b981',      # Green
        'warning': '#f59e0b',      # Amber
        'error': '#ef4444',        # Red
        'sidebar': '#0f172a',      # Sidebar background
        'card': '#1e293b',         # Card background
        'accent': '#8b5cf6',       # Purple accent
        'input_bg': '#374151',     # Input background
        'input_border': '#6b7280', # Input border (lighter for better visibility)
    }

class ModernFonts:
    """Modern font configuration inspired by Notion/Linear"""
    
    @staticmethod
    def get_heading_large():
        return ctk.CTkFont(family="Segoe UI", size=28, weight="bold")

    @staticmethod
    def get_heading_medium():
        return ctk.CTkFont(family="Segoe UI", size=20, weight="bold")

    @staticmethod
    def get_heading_small():
        return ctk.CTkFont(family="Segoe UI", size=16, weight="bold")

    @staticmethod
    def get_body_large():
        return ctk.CTkFont(family="Segoe UI", size=14, weight="normal")

    @staticmethod
    def get_body_medium():
        return ctk.CTkFont(family="Segoe UI", size=12, weight="normal")

    @staticmethod
    def get_body_small():
        return ctk.CTkFont(family="Segoe UI", size=11, weight="normal")

    @staticmethod
    def get_button():
        return ctk.CTkFont(family="Segoe UI", size=13, weight="normal")

    @staticmethod
    def get_caption():
        return ctk.CTkFont(family="Segoe UI", size=10, weight="normal")

# Global font instances (initialized after tkinter root is created)
HEADING_LARGE = None
HEADING_MEDIUM = None
HEADING_SMALL = None
BODY_LARGE = None
BODY_MEDIUM = None
BODY_SMALL = None
BUTTON = None
CAPTION = None

def init_fonts():
    """Initialize fonts after tkinter root is created"""
    global HEADING_LARGE, HEADING_MEDIUM, HEADING_SMALL, BODY_LARGE, BODY_MEDIUM, BODY_SMALL, BUTTON, CAPTION
    HEADING_LARGE = ModernFonts.get_heading_large()
    HEADING_MEDIUM = ModernFonts.get_heading_medium()
    HEADING_SMALL = ModernFonts.get_heading_small()
    BODY_LARGE = ModernFonts.get_body_large()
    BODY_MEDIUM = ModernFonts.get_body_medium()
    BODY_SMALL = ModernFonts.get_body_small()
    BUTTON = ModernFonts.get_button()
    CAPTION = ModernFonts.get_caption()

class AppConfig:
    """Application configuration constants"""
    
    # Application metadata
    APP_NAME = "TaskFlow AI"
    APP_SUBTITLE = "Intelligent Task Automation"
    APP_VERSION = "1.0.0"
    
    # Window settings
    WINDOW_TITLE = "TaskFlow AI - Intelligent Task Automation"
    WINDOW_SIZE = "1400x900"
    MIN_WINDOW_SIZE = (1200, 800)
    
    # Database settings
    DATABASE_NAME = "gmail_manager.db"
    
    # Session settings
    SESSION_FILE = "session.json"
    SESSION_TIMEOUT = 3600  # 1 hour in seconds
    
    # Email settings
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587
    
    # API settings
    GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-latest:generateContent"
    
    # File paths
    CONFIG_FILE = "config.json"
    GMAIL_GUIDE_FILE = "GMAIL_SETUP_GUIDE.md"
    
    # Validation constants
    MAX_FAILED_LOGIN_ATTEMPTS = 5
    MAX_CLEANUP_INTERVAL_HOURS = 8760  # 365 days
    
    # UI constants
    SIDEBAR_WIDTH = 280
    
    # Logging configuration
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"

class APIKeys:
    """API key management"""
    
    @staticmethod
    def get_gemini_api_key():
        """Get Gemini API key from environment"""
        return os.getenv("GEMINI_API_KEY")
    
    @staticmethod
    def get_all_env_vars():
        """Get all relevant environment variables"""
        return {
            'GEMINI_API_KEY': os.getenv("GEMINI_API_KEY"),
            # Add other API keys here as needed
        }

class ThemeManager:
    """Manages dark/light theme switching"""
    
    def __init__(self):
        self.current_theme = "light"
        self.theme_callbacks = []

    def toggle_theme(self):
        """Toggle between light and dark themes"""
        self.current_theme = "dark" if self.current_theme == "light" else "light"
        ctk.set_appearance_mode(self.current_theme)

        # Notify all registered callbacks
        for callback in self.theme_callbacks:
            callback(self.current_theme)

    def register_callback(self, callback):
        """Register a callback for theme changes"""
        self.theme_callbacks.append(callback)

    def get_colors(self):
        """Get current theme colors"""
        return UIColors.DARK if self.current_theme == "dark" else UIColors.LIGHT

# Global theme manager instance
theme_manager = ThemeManager()

# Gmail setup guide content
GMAIL_SETUP_GUIDE = """Gmail App Password Setup Guide

To use Gmail for sending emails, you need to create an App Password:

1. Enable 2-Factor Authentication:
   • Go to myaccount.google.com
   • Click "Security" → "2-Step Verification"
   • Follow prompts to enable if not already done

2. Generate App Password:
   • In Security section, click "App passwords"
   • Select "Mail" and "Other (Custom name)"
   • Enter "TaskFlow AI Email App"
   • Click "Generate"
   • Copy the 16-character password

3. Use in Application:
   • Enter your Gmail address in "Gmail Email" field
   • Enter the 16-character App Password (not your regular password)
   • Click "Test Gmail Connection" to verify

Important Notes:
• Never use your regular Gmail password
• Keep the App Password secure
• You can revoke App Passwords anytime
• Each App Password is unique to this application

Troubleshooting:
• "Invalid credentials" → Check you're using App Password, not regular password
• "Connection timeout" → Check internet connection and firewall
• Still having issues? → Try generating a new App Password

Remember: Use the 16-character App Password, not your regular Gmail password!"""
