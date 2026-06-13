import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import json
import os
import smtplib
import threading
import time
import schedule
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import requests
import hashlib
import shutil
from pathlib import Path
import re
import logging
from dotenv import load_dotenv
import google.generativeai as genai

# Modern UI Configuration
ctk.set_appearance_mode("system")  # Auto-detect system theme
ctk.set_default_color_theme("blue")

# Modern Color Palette (Notion/Linear inspired)
class UIColors:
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
        'text_input': '#1f2937',   # Dark text for inputs
        'placeholder': '#9ca3af',  # Placeholder text
        'success': '#10b981',      # Green
        'warning': '#f59e0b',      # Amber
        'error': '#ef4444',        # Red
        'sidebar': '#fafbfc',      # Sidebar background
        'card': '#ffffff',         # Card background
        'accent': '#8b5cf6',       # Purple accent
        'input_bg': '#ffffff',     # Input background
        'input_border': '#d1d5db', # Input border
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
        'input_border': '#4b5563', # Input border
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

# Create font instances after app initialization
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

# Global theme manager
theme_manager = ThemeManager()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class Validator:
    @staticmethod
    def validate_email(email):
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_password(password):
        """Validate password strength with specific error messages for popup display"""
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        if len(password) > 10:
            return False, "Password must be 10 characters or less"
        if not re.search(r'[A-Z]', password):
            return False, "Password must contain at least one uppercase letter"
        if not re.search(r'[a-z]', password):
            return False, "Password must contain at least one lowercase letter"
        if not re.search(r'\d', password):
            return False, "Password must contain at least one number"
        return True, "Password is valid"
    
    @staticmethod
    def validate_gmail_credentials(email, app_password):
        """Validate Gmail credentials by attempting connection"""
        try:
            server = smtplib.SMTP("smtp.gmail.com", 587)
            server.starttls()
            server.login(email, app_password)
            server.quit()
            return True, "Gmail credentials are valid"
        except smtplib.SMTPAuthenticationError:
            return False, "Invalid Gmail credentials or app password"
        except Exception as e:
            return False, f"Connection error: {str(e)}"
    
    @staticmethod
    def validate_folder_path(path):
        """Validate folder path"""
        if not path:
            return False, "Please select a folder path"
        if not os.path.exists(path):
            return False, "Selected folder does not exist"
        if not os.path.isdir(path):
            return False, "Selected path is not a directory"
        if not os.access(path, os.R_OK | os.W_OK):
            return False, "No read/write permissions for selected folder"
        return True, "Folder path is valid"
    
    @staticmethod
    def validate_interval(interval_str):
        """Validate cleanup interval"""
        try:
            interval = float(interval_str)
            if interval <= 0:
                return False, "Interval must be greater than 0"
            if interval > 8760:  # 365 days
                return False, "Interval cannot exceed 365 days (8760 hours)"
            return True, "Interval is valid"
        except ValueError:
            return False, "Please enter a valid number for interval"

class SessionManager:
    def __init__(self):
        self.session_file = 'session.json'
        self.session_timeout = 3600  # 1 hour in seconds
    
    def create_session(self, user_id, email):
        """Create a new session"""
        session_data = {
            'user_id': user_id,
            'email': email,
            'created_at': time.time(),
            'last_activity': time.time()
        }
        with open(self.session_file, 'w') as f:
            json.dump(session_data, f)
        return session_data
    
    def get_session(self):
        """Get current session if valid"""
        try:
            if os.path.exists(self.session_file):
                with open(self.session_file, 'r') as f:
                    session_data = json.load(f)
                
                # Check if session is expired
                if time.time() - session_data.get('last_activity', 0) > self.session_timeout:
                    self.destroy_session()
                    return None
                
                # Update last activity
                session_data['last_activity'] = time.time()
                with open(self.session_file, 'w') as f:
                    json.dump(session_data, f)
                
                return session_data
        except:
            pass
        return None
    
    def destroy_session(self):
        """Destroy current session"""
        if os.path.exists(self.session_file):
            os.remove(self.session_file)

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('gmail_manager.db', check_same_thread=False)
        self.create_tables()
        self.lock = threading.Lock()
    
    def create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                failed_login_attempts INTEGER DEFAULT 0,
                last_login TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cleanup_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                folder_path TEXT,
                interval_hours REAL,
                is_active BOOLEAN DEFAULT 1,
                last_cleanup TIMESTAMP,
                files_deleted INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS email_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                recipient TEXT,
                subject TEXT,
                status TEXT DEFAULT 'sent',
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS app_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                setting_key TEXT,
                setting_value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, setting_key)
            )
        ''')
        
        self.conn.commit()
    
    def add_user(self, email, password):
        with self.lock:
            cursor = self.conn.cursor()
            hashed_password = hashlib.sha256(password.encode()).hexdigest()
            try:
                cursor.execute("INSERT INTO users (email, password) VALUES (?, ?)", 
                             (email, hashed_password))
                self.conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                return None
    
    def verify_user(self, email, password):
        with self.lock:
            cursor = self.conn.cursor()
            hashed_password = hashlib.sha256(password.encode()).hexdigest()
            
            # Check failed login attempts
            cursor.execute("SELECT failed_login_attempts FROM users WHERE email = ?", (email,))
            result = cursor.fetchone()
            if result and result[0] >= 5:
                return None, "Account locked due to too many failed login attempts"
            
            cursor.execute("SELECT id, is_active FROM users WHERE email = ? AND password = ?", 
                          (email, hashed_password))
            user = cursor.fetchone()
            
            if user:
                if not user[1]:  # Check if account is active
                    return None, "Account is deactivated"
                
                # Reset failed attempts and update last login
                cursor.execute("""UPDATE users SET failed_login_attempts = 0, 
                                 last_login = CURRENT_TIMESTAMP WHERE email = ?""", (email,))
                self.conn.commit()
                return user[0], "Login successful"
            else:
                # Increment failed login attempts
                cursor.execute("""UPDATE users SET failed_login_attempts = 
                                 failed_login_attempts + 1 WHERE email = ?""", (email,))
                self.conn.commit()
                return None, "Invalid email or password"
    
    def save_setting(self, user_id, key, value):
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""INSERT OR REPLACE INTO app_settings 
                             (user_id, setting_key, setting_value, updated_at) 
                             VALUES (?, ?, ?, CURRENT_TIMESTAMP)""", 
                          (user_id, key, value))
            self.conn.commit()
    
    def get_setting(self, user_id, key, default=None):
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("SELECT setting_value FROM app_settings WHERE user_id = ? AND setting_key = ?", 
                          (user_id, key))
            result = cursor.fetchone()
            return result[0] if result else default

class GeminiAI:
    def __init__(self, api_key=None):
        load_dotenv()
        api_key = os.getenv("GEMINI_API_KEY")
        genai.configure(api_key=api_key)
        self.api_key = api_key
        self.api_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-latest:generateContent"
    
    def set_api_key(self, api_key):
        self.api_key = api_key
    
    def test_api_key(self):
        """Test if API key is valid"""
        if not self.api_key:
            return False, "API key not provided"
        
        try:
            response = self.generate_email("Test prompt", test_mode=True)
            print(response)
            if "Error" not in response:
                return True, "API key is valid"
            else:
                return False, "Invalid API key or quota exceeded"
        except:
            return False, "Failed to connect to Gemini API"
    
    def generate_email(self, prompt, test_mode=False):
        if not self.api_key:
            return "Error: Gemini API key not configured. Please set it in Settings."
        
        try:
            headers = {
                'Content-Type': 'application/json',
            }
            
            test_prompt = "Hello" if test_mode else f"Generate a professional email based on this prompt: {prompt}. Make it concise and professional."
            
            data = {
                "contents": [{
                    "parts": [{
                        "text": test_prompt
                    }]
                }]
            }
            
            response = requests.post(f"{self.api_url}?key={self.api_key}", 
                                   headers=headers, json=data, timeout=30)
            print("new hai")
            print(response)
            print(self.api_key)
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    return result['candidates'][0]['content']['parts'][0]['text']
                else:
                    return "Error: No response generated from Gemini API"
            elif response.status_code == 400:
                return "Error: Invalid API key or request format"
            elif response.status_code == 429:
                return "Error: API quota exceeded. Please try again later."
            else:
                return f"Error: API request failed with status {response.status_code}"
                
        except requests.exceptions.Timeout:
            return "Error: Request timeout. Please try again."
        except requests.exceptions.ConnectionError:
            return "Error: Connection failed. Please check your internet connection."
        except Exception as e:
            return f"Error generating email: {str(e)}"

class EmailSender:
    def __init__(self):
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
    
    def send_email(self, sender_email, app_password, recipient, subject, body):
        try:
            # Validate email addresses
            if not Validator.validate_email(sender_email):
                return False, "Invalid sender email format"
            if not Validator.validate_email(recipient):
                return False, f"Invalid recipient email format: {recipient}"
            
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = recipient
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(sender_email, app_password)
            server.send_message(msg)
            server.quit()
            
            logging.info(f"Email sent successfully to {recipient}")
            return True, "Email sent successfully!"
            
        except smtplib.SMTPAuthenticationError:
            return False, "Gmail authentication failed. Check your email and app password."
        except smtplib.SMTPRecipientsRefused:
            return False, f"Recipient email address rejected: {recipient}"
        except smtplib.SMTPException as e:
            return False, f"SMTP error: {str(e)}"
        except Exception as e:
            return False, f"Error sending email: {str(e)}"
    
    def send_bulk_emails(self, sender_email, app_password, recipients, subject, body, progress_callback=None):
        results = []
        total = len(recipients)
        
        for i, recipient in enumerate(recipients):
            success, message = self.send_email(sender_email, app_password, 
                                             recipient.strip(), subject, body)
            results.append((recipient, success, message))
            
            if progress_callback:
                progress_callback(i + 1, total)
            
            # Small delay to avoid rate limiting
            time.sleep(0.5)
        
        return results

class FolderCleaner:
    def __init__(self):
        self.active_tasks = {}
        self.running = True
    
    def clean_folder(self, folder_path, hours_old=24):
        try:
            folder = Path(folder_path)
            if not folder.exists():
                return False, "Folder does not exist", 0
            
            current_time = time.time()
            deleted_files = 0
            errors = []
            
            for file_path in folder.rglob('*'):
                if file_path.is_file():
                    try:
                        file_age = current_time - file_path.stat().st_mtime
                        if file_age > (hours_old * 3600):  # Convert hours to seconds
                            file_path.unlink()
                            deleted_files += 1
                    except Exception as e:
                        errors.append(f"Error deleting {file_path}: {e}")
            
            message = f"Deleted {deleted_files} files"
            if errors:
                message += f" ({len(errors)} errors)"
            
            logging.info(f"Folder cleanup completed: {message}")
            return True, message, deleted_files
            
        except Exception as e:
            error_msg = f"Error cleaning folder: {str(e)}"
            logging.error(error_msg)
            return False, error_msg, 0
    
    def schedule_cleanup(self, task_id, folder_path, interval_hours, callback=None):
        def cleanup_job():
            while self.running and task_id in self.active_tasks:
                success, message, files_deleted = self.clean_folder(folder_path, 24)
                
                if callback:
                    callback(task_id, success, message, files_deleted)
                
                # Sleep for interval
                sleep_time = interval_hours * 3600
                elapsed = 0
                while elapsed < sleep_time and task_id in self.active_tasks:
                    time.sleep(60)  # Check every minute
                    elapsed += 60
        
        thread = threading.Thread(target=cleanup_job, daemon=True)
        self.active_tasks[task_id] = {
            'thread': thread,
            'folder_path': folder_path,
            'interval_hours': interval_hours,
            'started_at': datetime.now()
        }
        thread.start()
        logging.info(f"Started cleanup task {task_id} for {folder_path}")
    
    def stop_cleanup(self, task_id):
        if task_id in self.active_tasks:
            del self.active_tasks[task_id]
            logging.info(f"Stopped cleanup task {task_id}")

class SettingsWindow(ctk.CTkToplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.title("Settings")
        self.geometry("500x400")
        self.resizable(False, False)
        
        # Center the window
        self.transient(parent)
        self.grab_set()
        
        self.setup_ui()
        self.load_settings()
    
    def setup_ui(self):
        main_frame = ctk.CTkFrame(self, fg_color="#ffffff", corner_radius=0)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        title = ctk.CTkLabel(main_frame, text="Application Settings", 
                            font=ctk.CTkFont(size=24, weight="bold"),
                            text_color="#2c3e50")
        title.pack(pady=(20, 30))
        
        # Gemini API Section
        api_frame = ctk.CTkFrame(main_frame, fg_color="#f8f9fa", corner_radius=10)
        api_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        api_title = ctk.CTkLabel(api_frame, text="Gemini AI Configuration", 
                                font=ctk.CTkFont(size=16, weight="bold"))
        api_title.pack(anchor="w", padx=20, pady=(15, 10))
        
        api_label = ctk.CTkLabel(api_frame, text="Gemini API Key:")
        api_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.api_key_entry = ctk.CTkEntry(api_frame, 
                                         placeholder_text="Enter your Gemini API key",
                                         show="*",
                                         height=40)
        self.api_key_entry.pack(fill="x", padx=20, pady=(5, 10))
        
        # API key buttons
        api_btn_frame = ctk.CTkFrame(api_frame, fg_color="transparent")
        api_btn_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        test_api_btn = ctk.CTkButton(api_btn_frame, text="Test API Key", 
                                    width=120,
                                    command=self.test_api_key)
        test_api_btn.pack(side="left", padx=(0, 10))
        
        show_key_btn = ctk.CTkButton(api_btn_frame, text="Show/Hide", 
                                    width=100,
                                    fg_color="#95a5a6",
                                    hover_color="#7f8c8d",
                                    command=self.toggle_api_key_visibility)
        show_key_btn.pack(side="left")
        
        # Get API key link
        api_help = ctk.CTkLabel(api_frame, 
                               text="Get your API key from: https://makersuite.google.com/app/apikey",
                               font=ctk.CTkFont(size=10),
                               text_color="#7f8c8d")
        api_help.pack(anchor="w", padx=20, pady=(0, 15))
        
        # Email Settings Section
        email_frame = ctk.CTkFrame(main_frame, fg_color="#f8f9fa", corner_radius=10)
        email_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        email_title = ctk.CTkLabel(email_frame, text="Email Settings", 
                                  font=ctk.CTkFont(size=16, weight="bold"))
        email_title.pack(anchor="w", padx=20, pady=(15, 10))
        
        # Default Gmail
        gmail_label = ctk.CTkLabel(email_frame, text="Default Gmail Address:")
        gmail_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.default_gmail = ctk.CTkEntry(email_frame, 
                                         placeholder_text="your.email@gmail.com",
                                         height=40)
        self.default_gmail.pack(fill="x", padx=20, pady=(5, 15))
        
        # Action buttons
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        save_btn = ctk.CTkButton(btn_frame, text="Save Settings", 
                                height=40,
                                font=ctk.CTkFont(size=16, weight="bold"),
                                command=self.save_settings)
        save_btn.pack(side="left", padx=(0, 10))
        
        cancel_btn = ctk.CTkButton(btn_frame, text="Cancel", 
                                  fg_color="#95a5a6",
                                  hover_color="#7f8c8d",
                                  height=40,
                                  command=self.destroy)
        cancel_btn.pack(side="left")
    
    def load_settings(self):
        db = Database()
        
        # Load API key
        api_key = db.get_setting(self.app.current_user_id, 'gemini_api_key', '')
        if api_key:
            self.api_key_entry.insert(0, api_key)
        
        # Load default Gmail
        default_gmail = db.get_setting(self.app.current_user_id, 'default_gmail', '')
        if default_gmail:
            self.default_gmail.insert(0, default_gmail)
    
    def save_settings(self):
        db = Database()
        
        api_key = self.api_key_entry.get()
        default_gmail = self.default_gmail.get()
        
        # Validate Gmail if provided
        if default_gmail and not Validator.validate_email(default_gmail):
            messagebox.showerror("Error", "Invalid Gmail address format")
            return
        
        # Save settings
        db.save_setting(self.app.current_user_id, 'gemini_api_key', api_key)
        db.save_setting(self.app.current_user_id, 'default_gmail', default_gmail)
        
        # Update app's Gemini AI instance
        self.app.dashboard_frame.gemini_ai.set_api_key(api_key)
        
        # Fill default Gmail in forms if provided
        if default_gmail:
            self.app.dashboard_frame.gmail_email.delete(0, "end")
            self.app.dashboard_frame.gmail_email.insert(0, default_gmail)
            self.app.dashboard_frame.bulk_gmail_email.delete(0, "end")
            self.app.dashboard_frame.bulk_gmail_email.insert(0, default_gmail)
        
        messagebox.showinfo("Success", "Settings saved successfully!")
        self.destroy()
    
    def test_api_key(self):
        api_key = self.api_key_entry.get()
        if not api_key:
            messagebox.showerror("Error", "Please enter an API key first")
            return
        
        # Show testing message
        test_btn = None
        for widget in self.winfo_children():
            if hasattr(widget, 'winfo_children'):
                for child in widget.winfo_children():
                    if hasattr(child, 'winfo_children'):
                        for grandchild in child.winfo_children():
                            if isinstance(grandchild, ctk.CTkButton) and "Test" in grandchild.cget("text"):
                                test_btn = grandchild
                                break
        
        if test_btn:
            original_text = test_btn.cget("text")
            test_btn.configure(text="Testing...")
            test_btn.configure(state="disabled")
            self.update()
        
        # Test API key
        gemini = GeminiAI(api_key)
        success, message = gemini.test_api_key()
        
        # Restore button
        if test_btn:
            test_btn.configure(text=original_text)
            test_btn.configure(state="normal")
        
        if success:
            messagebox.showinfo("Success", "API key is valid and working!")
        else:
            messagebox.showerror("Error", f"API key test failed: {message}")
    
    def toggle_api_key_visibility(self):
        current_show = self.api_key_entry.cget("show")
        if current_show == "*":
            self.api_key_entry.configure(show="")
        else:
            self.api_key_entry.configure(show="*")

class LoginFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.db = Database()
        self.session_manager = SessionManager()
        self.colors = theme_manager.get_colors()

        # Register for theme updates
        theme_manager.register_callback(self.on_theme_change)

        self.setup_ui()
        self.check_existing_session()

    def on_theme_change(self, theme):
        """Handle theme changes"""
        self.colors = theme_manager.get_colors()
        self.update_colors()

    def update_colors(self):
        """Update UI colors based on current theme"""
        self.configure(fg_color="transparent")
        if hasattr(self, 'left_frame'):
            self.left_frame.configure(fg_color=self.colors['card'])
            self.right_frame.configure(fg_color=self.colors['primary'])

        # Update input fields
        if hasattr(self, 'email_entry'):
            self.email_entry.configure(
                border_color=self.colors['input_border'],
                fg_color=self.colors['input_bg'],
                text_color=self.colors['text_input'],
                placeholder_text_color=self.colors['placeholder']
            )

        if hasattr(self, 'password_entry'):
            self.password_entry.configure(
                border_color=self.colors['input_border'],
                fg_color=self.colors['input_bg'],
                text_color=self.colors['text_input'],
                placeholder_text_color=self.colors['placeholder']
            )

    def check_existing_session(self):
        """Check if there's a valid existing session"""
        session = self.session_manager.get_session()
        if session:
            self.app.current_user_id = session['user_id']
            self.app.current_user_email = session['email']
            self.app.show_dashboard()

    def setup_ui(self):
        # Main container with modern spacing
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(expand=True, fill="both", padx=60, pady=60)

        # Left side - Modern login form
        self.left_frame = ctk.CTkFrame(main_frame,
                                      fg_color=self.colors['card'],
                                      corner_radius=24,
                                      border_width=1,
                                      border_color=self.colors['border'])
        self.left_frame.pack(side="left", fill="both", expand=True, padx=(0, 30))

        # Right side - Modern illustration/branding
        self.right_frame = ctk.CTkFrame(main_frame,
                                       fg_color=self.colors['primary'],
                                       corner_radius=24)
        self.right_frame.pack(side="right", fill="both", expand=True)

        # Login form content with modern spacing
        login_container = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        login_container.pack(expand=True, fill="both", padx=50, pady=50)
        
        # Modern app branding
        brand_frame = ctk.CTkFrame(login_container, fg_color="transparent")
        brand_frame.pack(fill="x", pady=(0, 50))

        # App icon and title
        icon_title_frame = ctk.CTkFrame(brand_frame, fg_color="transparent")
        icon_title_frame.pack()

        app_icon = ctk.CTkLabel(icon_title_frame, text="🚀",
                               font=ctk.CTkFont(size=32))
        app_icon.pack(side="left", padx=(0, 12))

        title_stack = ctk.CTkFrame(icon_title_frame, fg_color="transparent")
        title_stack.pack(side="left")

        app_title = ctk.CTkLabel(title_stack, text="TaskFlow AI",
                                font=HEADING_LARGE,
                                text_color=self.colors['text_primary'])
        app_title.pack(anchor="w")

        subtitle = ctk.CTkLabel(title_stack, text="Intelligent Task Automation",
                               font=BODY_MEDIUM,
                               text_color=self.colors['text_secondary'])
        subtitle.pack(anchor="w")

        # Welcome message
        welcome_label = ctk.CTkLabel(login_container, text="Welcome back",
                                    font=HEADING_MEDIUM,
                                    text_color=self.colors['text_primary'])
        welcome_label.pack(anchor="w", pady=(0, 8))

        signin_label = ctk.CTkLabel(login_container, text="Sign in to your account to continue",
                                   font=BODY_MEDIUM,
                                   text_color=self.colors['text_secondary'])
        signin_label.pack(anchor="w", pady=(0, 32))

        # Modern form fields
        # Email field
        email_label = ctk.CTkLabel(login_container, text="Email",
                                  font=BODY_MEDIUM,
                                  text_color=self.colors['text_primary'])
        email_label.pack(anchor="w", pady=(0, 6))

        self.email_entry = ctk.CTkEntry(login_container,
                                       placeholder_text="Enter your email address",
                                       height=48,
                                       corner_radius=12,
                                       border_width=1,
                                       border_color=self.colors['input_border'],
                                       fg_color=self.colors['input_bg'],
                                       text_color=self.colors['text_input'],
                                       placeholder_text_color=self.colors['placeholder'],
                                       font=BODY_MEDIUM)
        self.email_entry.pack(fill="x", pady=(0, 20))
        self.email_entry.bind("<KeyRelease>", self.validate_form)

        # Password field
        password_label = ctk.CTkLabel(login_container, text="Password",
                                     font=BODY_MEDIUM,
                                     text_color=self.colors['text_primary'])
        password_label.pack(anchor="w", pady=(0, 6))

        self.password_entry = ctk.CTkEntry(login_container,
                                          placeholder_text="Enter your password",
                                          show="*",
                                          height=48,
                                          corner_radius=12,
                                          border_width=1,
                                          border_color=self.colors['input_border'],
                                          fg_color=self.colors['input_bg'],
                                          text_color=self.colors['text_input'],
                                          placeholder_text_color=self.colors['placeholder'],
                                          font=BODY_MEDIUM)
        self.password_entry.pack(fill="x", pady=(0, 24))
        self.password_entry.bind("<KeyRelease>", self.validate_form)
        self.password_entry.bind("<Return>", lambda e: self.login())
        
        # Validation message with modern styling
        self.validation_label = ctk.CTkLabel(login_container, text="",
                                           font=BODY_SMALL,
                                           text_color=self.colors['error'])
        self.validation_label.pack(pady=(0, 16))

        # Modern options row
        options_frame = ctk.CTkFrame(login_container, fg_color="transparent")
        options_frame.pack(fill="x", pady=(0, 32))

        self.remember_var = ctk.BooleanVar()
        remember_cb = ctk.CTkCheckBox(options_frame, text="Remember me",
                                     variable=self.remember_var,
                                     font=BODY_SMALL,
                                     text_color=self.colors['text_secondary'],
                                     fg_color=self.colors['primary'],
                                     hover_color=self.colors['primary_hover'])
        remember_cb.pack(side="left")

        forgot_btn = ctk.CTkButton(options_frame, text="Forgot Password?",
                                  fg_color="transparent",
                                  text_color=self.colors['primary'],
                                  hover_color=self.colors['surface'],
                                  font=BODY_SMALL,
                                  command=self.forgot_password)
        forgot_btn.pack(side="right")

        # Modern login button
        self.login_btn = ctk.CTkButton(login_container, text="Sign In",
                                      height=48,
                                      corner_radius=12,
                                      font=BUTTON,
                                      fg_color=self.colors['primary'],
                                      hover_color=self.colors['primary_hover'],
                                      command=self.login,
                                      state="disabled")
        self.login_btn.pack(fill="x", pady=(0, 24))

        # Modern sign up link
        signup_frame = ctk.CTkFrame(login_container, fg_color="transparent")
        signup_frame.pack(fill="x")

        signup_label = ctk.CTkLabel(signup_frame, text="Don't have an account?",
                                   font=BODY_SMALL,
                                   text_color=self.colors['text_secondary'])
        signup_label.pack(side="left")

        signup_btn = ctk.CTkButton(signup_frame, text="Sign Up",
                                  fg_color="transparent",
                                  text_color=self.colors['primary'],
                                  hover_color=self.colors['surface'],
                                  font=BODY_SMALL,
                                  command=self.show_signup)
        signup_btn.pack(side="left", padx=(8, 0))
        
        # Modern right side content
        right_content = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        right_content.pack(expand=True, fill="both", padx=50, pady=50)

        # Hero section
        hero_frame = ctk.CTkFrame(right_content, fg_color="transparent")
        hero_frame.pack(expand=True, fill="both")

        # Main headline
        welcome_label = ctk.CTkLabel(hero_frame, text="Automate Everything",
                                    font=HEADING_LARGE,
                                    text_color="white")
        welcome_label.pack(pady=(60, 16))

        # Subheadline
        quote_label = ctk.CTkLabel(hero_frame,
                                  text="Streamline your workflow with AI-powered\nemail management and intelligent folder cleanup.",
                                  font=BODY_LARGE,
                                  text_color="#e2e8f0",
                                  justify="center")
        quote_label.pack(pady=(0, 40))

        # Feature highlights
        features_frame = ctk.CTkFrame(hero_frame, fg_color="transparent")
        features_frame.pack(fill="x", pady=(0, 40))

        features = [
            ("🤖", "AI-Generated Emails", "Create professional emails with natural language"),
            ("📁", "Smart Cleanup", "Automated folder organization and maintenance"),
            ("⚡", "Bulk Operations", "Handle multiple tasks efficiently")
        ]

        for icon, title, desc in features:
            feature_item = ctk.CTkFrame(features_frame, fg_color="#1e293b",
                                       corner_radius=12)
            feature_item.pack(fill="x", pady=8)

            feature_content = ctk.CTkFrame(feature_item, fg_color="transparent")
            feature_content.pack(fill="x", padx=20, pady=16)

            icon_label = ctk.CTkLabel(feature_content, text=icon,
                                     font=ctk.CTkFont(size=20))
            icon_label.pack(side="left", padx=(0, 12))

            text_frame = ctk.CTkFrame(feature_content, fg_color="transparent")
            text_frame.pack(side="left", fill="x", expand=True)

            title_label = ctk.CTkLabel(text_frame, text=title,
                                      font=BODY_MEDIUM,
                                      text_color="white")
            title_label.pack(anchor="w")

            desc_label = ctk.CTkLabel(text_frame, text=desc,
                                     font=BODY_SMALL,
                                     text_color="#94a3b8")
            desc_label.pack(anchor="w")
        
        # Load saved credentials
        self.load_credentials()
    
    def validate_form(self, event=None):
        """Real-time form validation"""
        email = self.email_entry.get()
        password = self.password_entry.get()
        
        self.validation_label.configure(text="")
        
        if email and not Validator.validate_email(email):
            self.validation_label.configure(text="Invalid email format")
            self.login_btn.configure(state="disabled")
            return
        
        if email and password:
            self.login_btn.configure(state="normal")
        else:
            self.login_btn.configure(state="disabled")
    
    def load_credentials(self):
        try:
            if os.path.exists('config.json'):
                with open('config.json', 'r') as f:
                    config = json.load(f)
                    if config.get('remember'):
                        self.email_entry.insert(0, config.get('email', ''))
                        self.password_entry.insert(0, config.get('password', ''))
                        self.remember_var.set(True)
                        self.validate_form()
        except:
            pass
    
    def save_credentials(self):
        if self.remember_var.get():
            config = {
                'email': self.email_entry.get(),
                'password': self.password_entry.get(),
                'remember': True
            }
            with open('config.json', 'w') as f:
                json.dump(config, f)
        else:
            if os.path.exists('config.json'):
                os.remove('config.json')
    
    def login(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        
        # Validate inputs
        if not email or not password:
            self.validation_label.configure(text="Please fill in all fields")
            return
        
        if not Validator.validate_email(email):
            self.validation_label.configure(text="Invalid email format")
            return
        
        # Disable login button during authentication
        self.login_btn.configure(text="Signing in...", state="disabled")
        self.update()
        
        # Authenticate user
        user_id, message = self.db.verify_user(email, password)
        
        if user_id:
            self.save_credentials()
            self.app.current_user_id = user_id
            self.app.current_user_email = email
            
            # Create session
            self.session_manager.create_session(user_id, email)
            
            self.app.show_dashboard()
            messagebox.showinfo("Success", "Login successful!")
        else:
            self.validation_label.configure(text=message)
            self.login_btn.configure(text="Sign In", state="normal")
    
    def show_signup(self):
        signup_window = SignupWindow(self, self.db)
    
    def forgot_password(self):
        messagebox.showinfo("Forgot Password", 
                           "Please contact your administrator to reset your password.\n\n" +
                           "For security reasons, password reset functionality is not implemented in this demo.")

class SignupWindow(ctk.CTkToplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.title("Sign Up")
        self.geometry("450x750")
        self.resizable(False, False)
        
        # Center the window
        self.transient(parent)
        self.grab_set()
        
        self.setup_ui()
    
    def setup_ui(self):
        main_frame = ctk.CTkFrame(self, fg_color="#ffffff", corner_radius=0)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        title = ctk.CTkLabel(main_frame, text="Sign Up",
                            font=ctk.CTkFont(size=24, weight="bold"),
                            text_color="#2c3e50")
        title.pack(pady=(20, 30))
        
        # Email field
        email_label = ctk.CTkLabel(main_frame, text="Email Address", 
                                  font=ctk.CTkFont(size=14, weight="bold"))
        email_label.pack(anchor="w", padx=20, pady=(0, 5))
        
        self.email_entry = ctk.CTkEntry(main_frame, 
                                       placeholder_text="Enter your email",
                                       height=40)
        self.email_entry.pack(fill="x", padx=20, pady=(0, 15))
        self.email_entry.bind("<KeyRelease>", self.validate_form)
        
        # Password field
        password_label = ctk.CTkLabel(main_frame, text="Password", 
                                     font=ctk.CTkFont(size=14, weight="bold"))
        password_label.pack(anchor="w", padx=20, pady=(0, 5))
        
        self.password_entry = ctk.CTkEntry(main_frame, 
                                          placeholder_text="Enter your password",
                                          show="*",
                                          height=40)
        self.password_entry.pack(fill="x", padx=20, pady=(0, 15))
        self.password_entry.bind("<KeyRelease>", self.validate_form)
        
        # Confirm password field
        confirm_label = ctk.CTkLabel(main_frame, text="Confirm Password", 
                                    font=ctk.CTkFont(size=14, weight="bold"))
        confirm_label.pack(anchor="w", padx=20, pady=(0, 5))
        
        self.confirm_entry = ctk.CTkEntry(main_frame, 
                                         placeholder_text="Confirm your password",
                                         show="*",
                                         height=40)
        self.confirm_entry.pack(fill="x", padx=20, pady=(0, 15))
        self.confirm_entry.bind("<KeyRelease>", self.validate_form)
        self.confirm_entry.bind("<Return>", lambda e: self.signup())
        
        # Password requirements
        requirements_frame = ctk.CTkFrame(main_frame, fg_color="#f8f9fa", corner_radius=5)
        requirements_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        req_title = ctk.CTkLabel(requirements_frame, text="Password Requirements:", 
                                font=ctk.CTkFont(size=12, weight="bold"))
        req_title.pack(anchor="w", padx=10, pady=(10, 5))
        
        requirements = [
            "• 8-10 characters long",
            "• Contains uppercase letter",
            "• Contains lowercase letter",
            "• Contains at least one number"
        ]
        
        for req in requirements:
            req_label = ctk.CTkLabel(requirements_frame, text=req, 
                                    font=ctk.CTkFont(size=10),
                                    text_color="#7f8c8d")
            req_label.pack(anchor="w", padx=20, pady=(0, 2))
        
        # Add some padding at bottom
        ctk.CTkLabel(requirements_frame, text="").pack(pady=(0, 5))
        
        # Validation message
        self.validation_label = ctk.CTkLabel(main_frame, text="", 
                                           font=ctk.CTkFont(size=12),
                                           text_color="#e74c3c")
        self.validation_label.pack(pady=(0, 15))
        
        # Signup button
        self.signup_btn = ctk.CTkButton(main_frame, text="Sign Up",
                                       height=40,
                                       font=ctk.CTkFont(size=16, weight="bold"),
                                       command=self.signup,
                                       state="disabled")
        self.signup_btn.pack(fill="x", padx=20, pady=(0, 20))
        
        # Cancel button
        cancel_btn = ctk.CTkButton(main_frame, text="Cancel", 
                                  fg_color="#95a5a6",
                                  hover_color="#7f8c8d",
                                  height=40,
                                  command=self.destroy)
        cancel_btn.pack(fill="x", padx=20)
    
    def validate_form(self, event=None):
        """Real-time form validation"""
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        confirm = self.confirm_entry.get()
        
        self.validation_label.configure(text="")
        
        # Email validation
        if email and not Validator.validate_email(email):
            self.validation_label.configure(text="Invalid email format")
            self.signup_btn.configure(state="disabled")
            return
        
        # Password validation
        if password:
            is_valid, message = Validator.validate_password(password)
            if not is_valid:
                self.validation_label.configure(text=message)
                # Show popup message for password validation errors
                messagebox.showerror("Password Error", message)
                self.signup_btn.configure(state="disabled")
                return
        
        # Confirm password validation
        if password and confirm and password != confirm:
            self.validation_label.configure(text="Passwords do not match")
            # Show popup message for password mismatch
            messagebox.showerror("Password Error", "Passwords do not match. Please ensure both password fields are identical.")
            self.signup_btn.configure(state="disabled")
            return
        
        # Enable signup button if all fields are valid
        if email and password and confirm and password == confirm:
            is_valid, _ = Validator.validate_password(password)
            if is_valid and Validator.validate_email(email):
                self.signup_btn.configure(state="normal")
            else:
                self.signup_btn.configure(state="disabled")
        else:
            self.signup_btn.configure(state="disabled")
    
    def signup(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        confirm = self.confirm_entry.get()
        
        # Final validation
        if not email or not password or not confirm:
            self.validation_label.configure(text="Please fill in all fields")
            return
        
        if not Validator.validate_email(email):
            self.validation_label.configure(text="Invalid email format")
            return
        
        is_valid, message = Validator.validate_password(password)
        if not is_valid:
            self.validation_label.configure(text=message)
            # Show popup message for password validation errors
            messagebox.showerror("Password Error", message)
            return
        
        if password != confirm:
            self.validation_label.configure(text="Passwords do not match")
            # Show popup message for password mismatch
            messagebox.showerror("Password Error", "Passwords do not match. Please ensure both password fields are identical.")
            return
        
        # Disable signup button during registration
        self.signup_btn.configure(text="Signing Up...", state="disabled")
        self.update()
        
        # Create user
        user_id = self.db.add_user(email, password)
        
        if user_id:
            messagebox.showinfo("Success", "Account created successfully! You can now sign in.")
            self.destroy()
        else:
            self.validation_label.configure(text="Email already exists")
            self.signup_btn.configure(text="Sign Up", state="normal")

class DashboardFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.db = Database()
        self.colors = theme_manager.get_colors()
        self.current_view = "dashboard"

        # Register for theme updates
        theme_manager.register_callback(self.on_theme_change)

        # Initialize services with user settings
        api_key = self.db.get_setting(app.current_user_id, 'gemini_api_key', '')
        self.gemini_ai = GeminiAI(api_key)
        self.email_sender = EmailSender()
        self.folder_cleaner = FolderCleaner()

        self.setup_ui()
        self.load_user_settings()

    def on_theme_change(self, theme):
        """Handle theme changes"""
        self.colors = theme_manager.get_colors()
        self.update_colors()

    def update_colors(self):
        """Update UI colors based on current theme"""
        # Update main container
        if hasattr(self, 'container'):
            self.container.configure(fg_color="transparent")

        if hasattr(self, 'sidebar'):
            self.sidebar.configure(fg_color=self.colors['sidebar'])
            self.main_content.configure(fg_color=self.colors['background'])

        # Update all input fields and other components
        self.update_all_components_colors()

    def update_all_components_colors(self):
        """Update colors for all UI components"""
        # Update navigation buttons
        if hasattr(self, 'nav_buttons'):
            for view_id, btn in self.nav_buttons.items():
                if view_id == self.current_view:
                    btn.configure(fg_color=self.colors['primary'], text_color="white")
                else:
                    btn.configure(fg_color="transparent", text_color=self.colors['text_secondary'])

        # Update header
        if hasattr(self, 'page_title'):
            self.page_title.configure(text_color=self.colors['text_primary'])
        if hasattr(self, 'breadcrumb'):
            self.breadcrumb.configure(text_color=self.colors['text_secondary'])

        # Update main content background
        if hasattr(self, 'main_content'):
            self.main_content.configure(fg_color=self.colors['background'])

        # Update content frame background
        if hasattr(self, 'content_frame'):
            self.content_frame.configure(fg_color="transparent")
            # Also update scrollbar colors
            try:
                self.content_frame.configure(
                    scrollbar_button_color=self.colors['border'],
                    scrollbar_button_hover_color=self.colors['text_secondary']
                )
            except:
                pass  # In case scrollbar color options aren't available

        # Update header frame
        if hasattr(self, 'header_frame'):
            self.header_frame.configure(fg_color="transparent")

        # Refresh current view to update all components
        if hasattr(self, 'current_view'):
            self.update_main_content()

    def load_user_settings(self):
        """Load user-specific settings"""
        default_gmail = self.db.get_setting(self.app.current_user_id, 'default_gmail', '')
        if default_gmail and hasattr(self, 'gmail_email'):
            self.gmail_email.insert(0, default_gmail)
        if default_gmail and hasattr(self, 'bulk_gmail_email'):
            self.bulk_gmail_email.insert(0, default_gmail)

    def setup_ui(self):
        # Main container
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

        # Modern sidebar navigation
        self.sidebar = ctk.CTkFrame(self.container,
                                   width=280,
                                   fg_color=self.colors['sidebar'],
                                   corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Main content area
        self.main_content = ctk.CTkFrame(self.container,
                                        fg_color=self.colors['background'],
                                        corner_radius=0)
        self.main_content.pack(side="right", fill="both", expand=True)

        self.setup_sidebar()
        self.setup_main_content()

    def setup_sidebar(self):
        # Sidebar header
        header_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        header_frame.pack(fill="x", padx=24, pady=(32, 40))

        # App branding
        brand_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        brand_frame.pack(fill="x")

        app_icon = ctk.CTkLabel(brand_frame, text="🚀",
                               font=ctk.CTkFont(size=24))
        app_icon.pack(side="left", padx=(0, 12))

        app_name = ctk.CTkLabel(brand_frame, text="TaskFlow AI",
                               font=HEADING_SMALL,
                               text_color=self.colors['text_primary'])
        app_name.pack(side="left")

        # Navigation menu
        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(fill="x", padx=16, pady=(0, 32))

        # Navigation items
        nav_items = [
            ("📊", "Dashboard", "dashboard"),
            ("✉️", "Email Automation", "email"),
            ("📁", "Folder Cleanup", "cleanup"),
            ("📈", "Activity Logs", "logs"),
            ("⚙️", "Settings", "settings")
        ]

        self.nav_buttons = {}
        for icon, text, view_id in nav_items:
            btn = self.create_nav_button(nav_frame, icon, text, view_id)
            self.nav_buttons[view_id] = btn

        # User section at bottom
        user_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        user_frame.pack(side="bottom", fill="x", padx=16, pady=24)

        # Theme toggle
        theme_frame = ctk.CTkFrame(user_frame, fg_color="transparent")
        theme_frame.pack(fill="x", pady=(0, 16))

        theme_label = ctk.CTkLabel(theme_frame, text="🌙",
                                  font=ctk.CTkFont(size=16))
        theme_label.pack(side="left")

        self.theme_switch = ctk.CTkSwitch(theme_frame, text="Dark Mode",
                                         font=BODY_SMALL,
                                         command=self.toggle_theme)
        # Set initial state based on current theme
        if theme_manager.current_theme == "dark":
            self.theme_switch.select()
        self.theme_switch.pack(side="left", padx=(8, 0))

        # User info
        user_info_frame = ctk.CTkFrame(user_frame,
                                      fg_color=self.colors['surface'],
                                      corner_radius=12)
        user_info_frame.pack(fill="x", pady=(0, 16))

        user_content = ctk.CTkFrame(user_info_frame, fg_color="transparent")
        user_content.pack(fill="x", padx=16, pady=12)

        user_avatar = ctk.CTkLabel(user_content, text="👤",
                                  font=ctk.CTkFont(size=20))
        user_avatar.pack(side="left", padx=(0, 12))

        user_details = ctk.CTkFrame(user_content, fg_color="transparent")
        user_details.pack(side="left", fill="x", expand=True)

        user_name = ctk.CTkLabel(user_details,
                                text=self.app.current_user_email.split('@')[0].title(),
                                font=BODY_MEDIUM,
                                text_color=self.colors['text_primary'])
        user_name.pack(anchor="w")

        user_email = ctk.CTkLabel(user_details,
                                 text=self.app.current_user_email,
                                 font=BODY_SMALL,
                                 text_color=self.colors['text_secondary'])
        user_email.pack(anchor="w")

        # Logout button
        logout_btn = ctk.CTkButton(user_frame, text="Sign Out",
                                  height=36,
                                  corner_radius=8,
                                  fg_color=self.colors['error'],
                                  hover_color="#dc2626",
                                  font=BODY_SMALL,
                                  command=self.app.logout)
        logout_btn.pack(fill="x")

    def toggle_theme(self):
        """Toggle between light and dark themes"""
        theme_manager.toggle_theme()
        # Update switch state if needed
        if hasattr(self, 'theme_switch'):
            if theme_manager.current_theme == "dark":
                if not self.theme_switch.get():
                    self.theme_switch.select()
            else:
                if self.theme_switch.get():
                    self.theme_switch.deselect()

    def create_nav_button(self, parent, icon, text, view_id):
        """Create a modern navigation button"""
        btn = ctk.CTkButton(parent,
                           text=f"{icon}  {text}",
                           height=44,
                           corner_radius=12,
                           fg_color="transparent",
                           text_color=self.colors['text_secondary'],
                           hover_color=self.colors['surface'],
                           font=BODY_MEDIUM,
                           anchor="w",
                           command=lambda: self.switch_view(view_id))
        btn.pack(fill="x", pady=2)
        return btn

    def switch_view(self, view_id):
        """Switch between different views"""
        # Update button states
        for btn_id, btn in self.nav_buttons.items():
            if btn_id == view_id:
                btn.configure(fg_color=self.colors['primary'],
                             text_color="white")
            else:
                btn.configure(fg_color="transparent",
                             text_color=self.colors['text_secondary'])

        self.current_view = view_id
        self.update_main_content()

    def setup_main_content(self):
        """Setup the main content area"""
        # Header
        self.header_frame = ctk.CTkFrame(self.main_content,
                                        fg_color="transparent",
                                        height=80)
        self.header_frame.pack(fill="x", padx=32, pady=(32, 0))
        self.header_frame.pack_propagate(False)

        # Page title and breadcrumb
        self.title_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.title_frame.pack(side="left", fill="y")

        self.page_title = ctk.CTkLabel(self.title_frame, text="Dashboard",
                                      font=HEADING_LARGE,
                                      text_color=self.colors['text_primary'])
        self.page_title.pack(anchor="w", pady=(8, 0))

        self.breadcrumb = ctk.CTkLabel(self.title_frame, text="Overview of your automation tasks",
                                      font=BODY_MEDIUM,
                                      text_color=self.colors['text_secondary'])
        self.breadcrumb.pack(anchor="w")

        # Content area
        self.content_frame = ctk.CTkScrollableFrame(self.main_content,
                                                   fg_color="transparent",
                                                   scrollbar_button_color=self.colors['border'],
                                                   scrollbar_button_hover_color=self.colors['text_secondary'])
        self.content_frame.pack(fill="both", expand=True, padx=32, pady=24)

        # Load default dashboard view
        self.current_view = "dashboard"
        if "dashboard" in self.nav_buttons:
            self.nav_buttons["dashboard"].configure(fg_color=self.colors['primary'],
                                                   text_color="white")
        self.update_main_content()

    def update_main_content(self):
        """Update main content based on current view"""
        # Update header based on current view
        view_info = {
            "dashboard": ("Dashboard", "Overview of your automation tasks"),
            "email": ("Email Automation", "Create and send AI-powered emails"),
            "cleanup": ("Folder Cleanup", "Automate your file organization"),
            "logs": ("Activity Logs", "Monitor your automation history"),
            "settings": ("Settings", "Configure your preferences")
        }

        if self.current_view in view_info:
            title, desc = view_info[self.current_view]
            self.page_title.configure(text=title)
            self.breadcrumb.configure(text=desc)

        # Clear content frame
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        if self.current_view == "dashboard":
            self.setup_dashboard_view()
        elif self.current_view == "email":
            self.setup_email_view()
        elif self.current_view == "cleanup":
            self.setup_cleanup_view()
        elif self.current_view == "logs":
            self.setup_logs_view()
        elif self.current_view == "settings":
            self.setup_settings_view()

    def open_settings(self):
        """Open settings view"""
        self.switch_view("settings")

    def setup_dashboard_view(self):
        """Setup the modern dashboard view"""
        # Stats cards row
        stats_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        stats_frame.pack(fill="x", pady=(0, 32))

        # Create stats cards
        stats_data = [
            ("📧", "Emails Sent", "127", "+12 this week", self.colors['primary']),
            ("🗂️", "Folders Cleaned", "43", "+5 this week", self.colors['success']),
            ("⚡", "Tasks Automated", "89", "+23 this week", self.colors['accent']),
            ("⏱️", "Time Saved", "24h", "+3h this week", self.colors['warning'])
        ]

        for i, (icon, title, value, change, color) in enumerate(stats_data):
            card = self.create_stat_card(stats_frame, icon, title, value, change, color)
            card.grid(row=0, column=i, padx=8, pady=0, sticky="ew")

        # Configure grid weights
        for i in range(4):
            stats_frame.grid_columnconfigure(i, weight=1)

        # Quick actions section
        actions_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        actions_frame.pack(fill="x", pady=(0, 32))

        actions_title = ctk.CTkLabel(actions_frame, text="Quick Actions",
                                    font=HEADING_MEDIUM,
                                    text_color=self.colors['text_primary'])
        actions_title.pack(anchor="w", pady=(0, 16))

        # Action buttons grid
        actions_grid = ctk.CTkFrame(actions_frame, fg_color="transparent")
        actions_grid.pack(fill="x")

        quick_actions = [
            ("✉️", "Send Email", "Create and send AI-generated emails", lambda: self.switch_view("email")),
            ("🧹", "Clean Folders", "Start automated folder cleanup", lambda: self.switch_view("cleanup")),
            ("📊", "View Logs", "Check recent activity and logs", lambda: self.switch_view("logs")),
            ("⚙️", "Settings", "Configure your automation preferences", lambda: self.switch_view("settings"))
        ]

        for i, (icon, title, desc, command) in enumerate(quick_actions):
            action_card = self.create_action_card(actions_grid, icon, title, desc, command)
            action_card.grid(row=i//2, column=i%2, padx=8, pady=8, sticky="ew")

        # Configure grid weights
        actions_grid.grid_columnconfigure(0, weight=1)
        actions_grid.grid_columnconfigure(1, weight=1)

        # Recent activity section
        activity_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        activity_frame.pack(fill="both", expand=True)

        activity_title = ctk.CTkLabel(activity_frame, text="Recent Activity",
                                     font=HEADING_MEDIUM,
                                     text_color=self.colors['text_primary'])
        activity_title.pack(anchor="w", pady=(0, 16))

        # Activity list
        activity_list = ctk.CTkFrame(activity_frame,
                                    fg_color=self.colors['card'],
                                    corner_radius=16)
        activity_list.pack(fill="both", expand=True)

        # Sample activity items
        activities = [
            ("📧", "Email sent to john@example.com", "2 minutes ago", self.colors['primary']),
            ("🗂️", "Downloads folder cleaned", "15 minutes ago", self.colors['success']),
            ("⚡", "Bulk email task completed", "1 hour ago", self.colors['accent']),
            ("📧", "AI email generated", "2 hours ago", self.colors['primary']),
            ("🗂️", "Desktop cleanup scheduled", "3 hours ago", self.colors['warning'])
        ]

        for i, (icon, text, time, color) in enumerate(activities):
            self.create_activity_item(activity_list, icon, text, time, color, i == 0)

    def create_stat_card(self, parent, icon, title, value, change, color):
        """Create a modern statistics card"""
        card = ctk.CTkFrame(parent,
                           fg_color=self.colors['card'],
                           corner_radius=16,
                           border_width=1,
                           border_color=self.colors['border'])

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=24, pady=20)

        # Header with icon
        header = ctk.CTkFrame(content, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))

        icon_label = ctk.CTkLabel(header, text=icon,
                                 font=ctk.CTkFont(size=24))
        icon_label.pack(side="left")

        # Value
        value_label = ctk.CTkLabel(content, text=value,
                                  font=HEADING_LARGE,
                                  text_color=self.colors['text_primary'])
        value_label.pack(anchor="w", pady=(0, 4))

        # Title
        title_label = ctk.CTkLabel(content, text=title,
                                  font=BODY_MEDIUM,
                                  text_color=self.colors['text_secondary'])
        title_label.pack(anchor="w", pady=(0, 8))

        # Change indicator
        change_label = ctk.CTkLabel(content, text=change,
                                   font=BODY_SMALL,
                                   text_color=color)
        change_label.pack(anchor="w")

        return card

    def create_action_card(self, parent, icon, title, desc, command):
        """Create a quick action card"""
        # Create a frame instead of button to avoid geometry manager conflicts
        card_frame = ctk.CTkFrame(parent,
                                 fg_color=self.colors['card'],
                                 corner_radius=16,
                                 border_width=1,
                                 border_color=self.colors['border'])

        # Make the entire frame clickable
        def on_click(event=None):
            command()

        card_frame.bind("<Button-1>", on_click)

        # Add hover effects
        def on_enter(event):
            card_frame.configure(fg_color=self.colors['surface'])

        def on_leave(event):
            card_frame.configure(fg_color=self.colors['card'])

        card_frame.bind("<Enter>", on_enter)
        card_frame.bind("<Leave>", on_leave)

        # Content frame
        content = ctk.CTkFrame(card_frame, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=16)

        # Make content clickable too
        content.bind("<Button-1>", on_click)
        content.bind("<Enter>", on_enter)
        content.bind("<Leave>", on_leave)

        # Icon
        icon_label = ctk.CTkLabel(content, text=icon,
                                 font=ctk.CTkFont(size=32))
        icon_label.pack(pady=(0, 12))
        icon_label.bind("<Button-1>", on_click)

        # Title
        title_label = ctk.CTkLabel(content, text=title,
                                  font=BODY_MEDIUM,
                                  text_color=self.colors['text_primary'])
        title_label.pack(pady=(0, 4))
        title_label.bind("<Button-1>", on_click)

        # Description
        desc_label = ctk.CTkLabel(content, text=desc,
                                 font=BODY_SMALL,
                                 text_color=self.colors['text_secondary'],
                                 wraplength=200)
        desc_label.pack()
        desc_label.bind("<Button-1>", on_click)

        return card_frame

    def create_activity_item(self, parent, icon, text, time, color, is_first=False):
        """Create an activity list item"""
        item = ctk.CTkFrame(parent, fg_color="transparent")
        item.pack(fill="x", padx=20, pady=(16 if is_first else 8, 8))

        # Icon with colored background
        icon_frame = ctk.CTkFrame(item,
                                 fg_color=color,
                                 width=40, height=40,
                                 corner_radius=20)
        icon_frame.pack(side="left", padx=(0, 16))
        icon_frame.pack_propagate(False)

        icon_label = ctk.CTkLabel(icon_frame, text=icon,
                                 font=ctk.CTkFont(size=16),
                                 text_color="white")
        icon_label.pack(expand=True)

        # Text content
        text_frame = ctk.CTkFrame(item, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True)

        text_label = ctk.CTkLabel(text_frame, text=text,
                                 font=BODY_MEDIUM,
                                 text_color=self.colors['text_primary'])
        text_label.pack(anchor="w")

        time_label = ctk.CTkLabel(text_frame, text=time,
                                 font=BODY_SMALL,
                                 text_color=self.colors['text_secondary'])
        time_label.pack(anchor="w")

    def setup_email_view(self):
        """Setup the modern email automation view"""
        # Email type selector
        type_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        type_frame.pack(fill="x", pady=(0, 24))

        type_title = ctk.CTkLabel(type_frame, text="Email Automation",
                                 font=HEADING_MEDIUM,
                                 text_color=self.colors['text_primary'])
        type_title.pack(anchor="w", pady=(0, 16))

        # Email type tabs
        self.email_tabview = ctk.CTkTabview(type_frame,
                                           corner_radius=16,
                                           fg_color=self.colors['card'],
                                           segmented_button_fg_color=self.colors['surface'],
                                           segmented_button_selected_color=self.colors['primary'])
        self.email_tabview.pack(fill="both", expand=True)

        # Add tabs
        self.email_tabview.add("Single Email")
        self.email_tabview.add("Bulk Email")

        self.setup_single_email_content()
        self.setup_bulk_email_content()

    def setup_single_email_content(self):
        """Setup single email automation content"""
        tab = self.email_tabview.tab("Single Email")

        # Main container
        container = ctk.CTkFrame(tab, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=24, pady=24)

        # Email form
        form_frame = ctk.CTkFrame(container,
                                 fg_color=self.colors['surface'],
                                 corner_radius=16)
        form_frame.pack(fill="x", pady=(0, 24))

        form_content = ctk.CTkFrame(form_frame, fg_color="transparent")
        form_content.pack(fill="x", padx=24, pady=24)

        # Form title
        form_title = ctk.CTkLabel(form_content, text="Compose Email",
                                 font=HEADING_SMALL,
                                 text_color=self.colors['text_primary'])
        form_title.pack(anchor="w", pady=(0, 20))

        # Email fields in grid
        fields_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        fields_frame.pack(fill="x", pady=(0, 20))

        # Gmail account
        gmail_label = ctk.CTkLabel(fields_frame, text="Gmail Account",
                                  font=BODY_MEDIUM,
                                  text_color=self.colors['text_primary'])
        gmail_label.grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.gmail_email = ctk.CTkEntry(fields_frame,
                                       placeholder_text="your.email@gmail.com",
                                       height=44,
                                       corner_radius=12,
                                       border_width=1,
                                       border_color=self.colors['input_border'],
                                       fg_color=self.colors['input_bg'],
                                       text_color=self.colors['text_input'],
                                       placeholder_text_color=self.colors['placeholder'],
                                       font=BODY_MEDIUM)
        self.gmail_email.grid(row=1, column=0, sticky="ew", pady=(0, 16), padx=(0, 12))

        # App Password
        app_password_label = ctk.CTkLabel(fields_frame, text="Gmail App Password",
                                         font=BODY_MEDIUM,
                                         text_color=self.colors['text_primary'])
        app_password_label.grid(row=0, column=1, sticky="w", pady=(0, 6))

        self.app_password = ctk.CTkEntry(fields_frame,
                                        placeholder_text="Your Gmail App Password",
                                        show="*",
                                        height=44,
                                        corner_radius=12,
                                        border_width=1,
                                        border_color=self.colors['input_border'],
                                        fg_color=self.colors['input_bg'],
                                        text_color=self.colors['text_input'],
                                        placeholder_text_color=self.colors['placeholder'],
                                        font=BODY_MEDIUM)
        self.app_password.grid(row=1, column=1, sticky="ew", pady=(0, 16))

        # Recipient
        recipient_label = ctk.CTkLabel(fields_frame, text="Recipient",
                                      font=BODY_MEDIUM,
                                      text_color=self.colors['text_primary'])
        recipient_label.grid(row=2, column=0, sticky="w", pady=(0, 6))

        self.recipient = ctk.CTkEntry(fields_frame,
                                     placeholder_text="recipient@example.com",
                                     height=44,
                                     corner_radius=12,
                                     border_width=1,
                                     border_color=self.colors['input_border'],
                                     fg_color=self.colors['input_bg'],
                                     text_color=self.colors['text_input'],
                                     placeholder_text_color=self.colors['placeholder'],
                                     font=BODY_MEDIUM)
        self.recipient.grid(row=2, column=1, sticky="ew", pady=(0, 16))

        # Subject
        subject_label = ctk.CTkLabel(fields_frame, text="Subject",
                                    font=BODY_MEDIUM,
                                    text_color=self.colors['text_primary'])
        subject_label.grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 6))

        self.subject = ctk.CTkEntry(fields_frame,
                                   placeholder_text="Email subject",
                                   height=44,
                                   corner_radius=12,
                                   border_width=1,
                                   border_color=self.colors['input_border'],
                                   fg_color=self.colors['input_bg'],
                                   text_color=self.colors['text_input'],
                                   placeholder_text_color=self.colors['placeholder'],
                                   font=BODY_MEDIUM)
        self.subject.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 20))

        # Configure grid weights
        fields_frame.grid_columnconfigure(0, weight=1)
        fields_frame.grid_columnconfigure(1, weight=1)

        # Gmail App Password Help Section
        help_frame = ctk.CTkFrame(form_content, fg_color=self.colors['surface'], corner_radius=12)
        help_frame.pack(fill="x", pady=(0, 20))

        help_title = ctk.CTkLabel(help_frame, text="📋 Gmail App Password Setup",
                                 font=BODY_MEDIUM,
                                 text_color=self.colors['text_primary'])
        help_title.pack(anchor="w", padx=16, pady=(12, 8))

        help_text = """To use Gmail for sending emails, you need to create an App Password:

1. Go to your Google Account settings (myaccount.google.com)
2. Select "Security" from the left panel
3. Under "Signing in to Google", select "2-Step Verification" (enable if not already)
4. At the bottom, select "App passwords"
5. Select "Mail" and your device, then click "Generate"
6. Copy the 16-character password and paste it in the App Password field above

Note: Regular Gmail password won't work for security reasons."""

        help_label = ctk.CTkLabel(help_frame, text=help_text,
                                 font=BODY_SMALL,
                                 text_color=self.colors['text_secondary'],
                                 justify="left",
                                 wraplength=600)
        help_label.pack(anchor="w", padx=16, pady=(0, 12))

        # Buttons frame
        buttons_frame = ctk.CTkFrame(help_frame, fg_color="transparent")
        buttons_frame.pack(fill="x", padx=16, pady=(0, 12))

        # Test credentials button
        test_btn = ctk.CTkButton(buttons_frame, text="🔍 Test Gmail Connection",
                                width=180,
                                height=36,
                                corner_radius=8,
                                fg_color=self.colors['secondary'],
                                text_color=self.colors['text_primary'],
                                hover_color=self.colors['border'],
                                font=BODY_SMALL,
                                command=self.test_gmail_credentials)
        test_btn.pack(side="left", padx=(0, 12))

        # Setup guide button
        guide_btn = ctk.CTkButton(buttons_frame, text="📖 Setup Guide",
                                 width=120,
                                 height=36,
                                 corner_radius=8,
                                 fg_color=self.colors['accent'],
                                 hover_color="#7c3aed",
                                 font=BODY_SMALL,
                                 command=self.open_gmail_guide)
        guide_btn.pack(side="left")

        # AI prompt section
        ai_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        ai_frame.pack(fill="x", pady=(0, 20))

        ai_title = ctk.CTkLabel(ai_frame, text="🤖 AI Email Generation",
                               font=BODY_MEDIUM,
                               text_color=self.colors['text_primary'])
        ai_title.pack(anchor="w", pady=(0, 8))

        ai_desc = ctk.CTkLabel(ai_frame, text="Describe what you want the email to be about, and AI will generate professional content for you.",
                              font=BODY_SMALL,
                              text_color=self.colors['text_secondary'],
                              wraplength=600)
        ai_desc.pack(anchor="w", pady=(0, 12))

        self.prompt_entry = ctk.CTkEntry(ai_frame,
                                        placeholder_text="e.g., 'Write a professional follow-up email about the project proposal'",
                                        height=44,
                                        corner_radius=12,
                                        border_width=1,
                                        border_color=self.colors['input_border'],
                                        fg_color=self.colors['input_bg'],
                                        text_color=self.colors['text_input'],
                                        placeholder_text_color=self.colors['placeholder'],
                                        font=BODY_MEDIUM)
        self.prompt_entry.pack(fill="x", pady=(0, 12))

        # Generate button with better visibility
        generate_btn = ctk.CTkButton(ai_frame, text="✨ Generate Email Content",
                                    width=220,
                                    height=44,
                                    corner_radius=12,
                                    fg_color="#6366f1",  # Consistent primary color
                                    hover_color="#4f46e5",
                                    text_color="white",
                                    font=BUTTON,
                                    command=self.generate_email)
        generate_btn.pack(anchor="w", pady=(12, 0))

        # Email body
        body_label = ctk.CTkLabel(form_content, text="Email Content",
                                 font=BODY_MEDIUM,
                                 text_color=self.colors['text_primary'])
        body_label.pack(anchor="w", pady=(0, 8))

        self.email_body = ctk.CTkTextbox(form_content,
                                        height=200,
                                        corner_radius=12,
                                        border_width=1,
                                        border_color=self.colors['input_border'],
                                        fg_color=self.colors['input_bg'],
                                        text_color=self.colors['text_input'],
                                        font=BODY_MEDIUM)
        self.email_body.pack(fill="x", pady=(0, 20))

        # Action buttons
        actions_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        actions_frame.pack(fill="x")

        send_btn = ctk.CTkButton(actions_frame, text="📧 Send Email",
                                height=44,
                                corner_radius=12,
                                fg_color=self.colors['primary'],
                                hover_color=self.colors['primary_hover'],
                                font=BUTTON,
                                command=self.send_single_email)
        send_btn.pack(side="right", padx=(12, 0))

        save_btn = ctk.CTkButton(actions_frame, text="💾 Save Draft",
                                height=44,
                                corner_radius=12,
                                fg_color="transparent",
                                border_width=1,
                                border_color=self.colors['border'],
                                text_color=self.colors['text_primary'],
                                hover_color=self.colors['surface'],
                                font=BUTTON)
        save_btn.pack(side="right")

    def setup_bulk_email_content(self):
        """Setup bulk email automation content"""
        tab = self.email_tabview.tab("Bulk Email")

        # Main container
        container = ctk.CTkFrame(tab, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=24, pady=24)

        # Bulk email form
        form_frame = ctk.CTkFrame(container,
                                 fg_color=self.colors['surface'],
                                 corner_radius=16)
        form_frame.pack(fill="x", pady=(0, 24))

        form_content = ctk.CTkFrame(form_frame, fg_color="transparent")
        form_content.pack(fill="x", padx=24, pady=24)

        # Form title
        form_title = ctk.CTkLabel(form_content, text="Bulk Email Campaign",
                                 font=HEADING_SMALL,
                                 text_color=self.colors['text_primary'])
        form_title.pack(anchor="w", pady=(0, 20))

        # Gmail account
        gmail_label = ctk.CTkLabel(form_content, text="Gmail Account",
                                  font=BODY_MEDIUM,
                                  text_color=self.colors['text_primary'])
        gmail_label.pack(anchor="w", pady=(0, 6))

        self.bulk_gmail_email = ctk.CTkEntry(form_content,
                                            placeholder_text="your.email@gmail.com",
                                            height=44,
                                            corner_radius=12,
                                            border_width=1,
                                            border_color=self.colors['border'],
                                            fg_color=self.colors['background'],
                                            font=BODY_MEDIUM)
        self.bulk_gmail_email.pack(fill="x", pady=(0, 16))

        # Recipients file
        recipients_label = ctk.CTkLabel(form_content, text="Recipients File",
                                       font=BODY_MEDIUM,
                                       text_color=self.colors['text_primary'])
        recipients_label.pack(anchor="w", pady=(0, 6))

        recipients_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        recipients_frame.pack(fill="x", pady=(0, 16))

        self.recipients_file = ctk.CTkEntry(recipients_frame,
                                           placeholder_text="Select CSV file with email addresses",
                                           height=44,
                                           corner_radius=12,
                                           border_width=1,
                                           border_color=self.colors['border'],
                                           fg_color=self.colors['background'],
                                           font=BODY_MEDIUM)
        self.recipients_file.pack(side="left", fill="x", expand=True, padx=(0, 12))

        browse_btn = ctk.CTkButton(recipients_frame, text="📁 Browse",
                                  width=100,
                                  height=44,
                                  corner_radius=12,
                                  fg_color=self.colors['secondary'],
                                  text_color=self.colors['text_primary'],
                                  hover_color=self.colors['surface'],
                                  font=BUTTON,
                                  command=self.browse_recipients_file)
        browse_btn.pack(side="right")

        # Subject
        subject_label = ctk.CTkLabel(form_content, text="Subject",
                                    font=BODY_MEDIUM,
                                    text_color=self.colors['text_primary'])
        subject_label.pack(anchor="w", pady=(0, 6))

        self.bulk_subject = ctk.CTkEntry(form_content,
                                        placeholder_text="Email subject for bulk campaign",
                                        height=44,
                                        corner_radius=12,
                                        border_width=1,
                                        border_color=self.colors['border'],
                                        fg_color=self.colors['background'],
                                        font=BODY_MEDIUM)
        self.bulk_subject.pack(fill="x", pady=(0, 16))

        # Email body
        body_label = ctk.CTkLabel(form_content, text="Email Content",
                                 font=BODY_MEDIUM,
                                 text_color=self.colors['text_primary'])
        body_label.pack(anchor="w", pady=(0, 8))

        self.bulk_email_body = ctk.CTkTextbox(form_content,
                                             height=150,
                                             corner_radius=12,
                                             border_width=1,
                                             border_color=self.colors['border'],
                                             fg_color=self.colors['background'],
                                             font=BODY_MEDIUM)
        self.bulk_email_body.pack(fill="x", pady=(0, 20))

        # Action buttons
        actions_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        actions_frame.pack(fill="x")

        send_bulk_btn = ctk.CTkButton(actions_frame, text="📧 Send Bulk Emails",
                                     height=44,
                                     corner_radius=12,
                                     fg_color=self.colors['primary'],
                                     hover_color=self.colors['primary_hover'],
                                     font=BUTTON,
                                     command=self.send_bulk_emails)
        send_bulk_btn.pack(side="right", padx=(12, 0))

        preview_btn = ctk.CTkButton(actions_frame, text="👁️ Preview",
                                   height=44,
                                   corner_radius=12,
                                   fg_color="transparent",
                                   border_width=1,
                                   border_color=self.colors['border'],
                                   text_color=self.colors['text_primary'],
                                   hover_color=self.colors['surface'],
                                   font=BUTTON)
        preview_btn.pack(side="right")

    def setup_cleanup_view(self):
        """Setup the folder cleanup view"""
        # Cleanup title
        title_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        title_frame.pack(fill="x", pady=(0, 24))

        title = ctk.CTkLabel(title_frame, text="Folder Cleanup Automation",
                            font=HEADING_MEDIUM,
                            text_color=self.colors['text_primary'])
        title.pack(anchor="w")

        # Add cleanup task form
        form_frame = ctk.CTkFrame(self.content_frame,
                                 fg_color=self.colors['card'],
                                 corner_radius=16)
        form_frame.pack(fill="x", pady=(0, 24))

        form_content = ctk.CTkFrame(form_frame, fg_color="transparent")
        form_content.pack(fill="x", padx=24, pady=24)

        form_title = ctk.CTkLabel(form_content, text="Schedule New Cleanup Task",
                                 font=HEADING_SMALL,
                                 text_color=self.colors['text_primary'])
        form_title.pack(anchor="w", pady=(0, 20))

        # Folder path
        path_label = ctk.CTkLabel(form_content, text="Folder Path",
                                 font=BODY_MEDIUM,
                                 text_color=self.colors['text_primary'])
        path_label.pack(anchor="w", pady=(0, 6))

        path_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        path_frame.pack(fill="x", pady=(0, 16))

        self.cleanup_path = ctk.CTkEntry(path_frame,
                                        placeholder_text="Select folder to clean up",
                                        height=44,
                                        corner_radius=12,
                                        border_width=1,
                                        border_color=self.colors['border'],
                                        fg_color=self.colors['surface'],
                                        font=BODY_MEDIUM)
        self.cleanup_path.pack(side="left", fill="x", expand=True, padx=(0, 12))

        browse_folder_btn = ctk.CTkButton(path_frame, text="📁 Browse",
                                         width=100,
                                         height=44,
                                         corner_radius=12,
                                         fg_color=self.colors['secondary'],
                                         text_color=self.colors['text_primary'],
                                         hover_color=self.colors['surface'],
                                         font=BUTTON,
                                         command=self.browse_cleanup_folder)
        browse_folder_btn.pack(side="right")

        # Cleanup interval
        interval_label = ctk.CTkLabel(form_content, text="Cleanup Interval",
                                     font=BODY_MEDIUM,
                                     text_color=self.colors['text_primary'])
        interval_label.pack(anchor="w", pady=(0, 6))

        self.cleanup_interval = ctk.CTkComboBox(form_content,
                                               values=["Daily", "Weekly", "Monthly"],
                                               height=44,
                                               corner_radius=12,
                                               border_width=1,
                                               border_color=self.colors['border'],
                                               fg_color=self.colors['surface'],
                                               font=BODY_MEDIUM)
        self.cleanup_interval.pack(fill="x", pady=(0, 20))

        # Action buttons
        actions_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        actions_frame.pack(fill="x")

        schedule_btn = ctk.CTkButton(actions_frame, text="⏰ Schedule Cleanup",
                                    height=44,
                                    corner_radius=12,
                                    fg_color=self.colors['primary'],
                                    hover_color=self.colors['primary_hover'],
                                    font=BUTTON,
                                    command=self.schedule_cleanup)
        schedule_btn.pack(side="right", padx=(12, 0))

        cleanup_now_btn = ctk.CTkButton(actions_frame, text="🧹 Clean Now",
                                       height=44,
                                       corner_radius=12,
                                       fg_color=self.colors['success'],
                                       hover_color="#059669",
                                       font=BUTTON,
                                       command=self.cleanup_now)
        cleanup_now_btn.pack(side="right")

    def setup_logs_view(self):
        """Setup the activity logs view"""
        # Logs title
        title_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        title_frame.pack(fill="x", pady=(0, 24))

        title = ctk.CTkLabel(title_frame, text="Activity Logs",
                            font=HEADING_MEDIUM,
                            text_color=self.colors['text_primary'])
        title.pack(side="left")

        # Filter controls
        filter_frame = ctk.CTkFrame(title_frame, fg_color="transparent")
        filter_frame.pack(side="right")

        filter_combo = ctk.CTkComboBox(filter_frame,
                                      values=["All Activities", "Email Sent", "Folder Cleaned", "AI Generated"],
                                      width=150,
                                      height=36,
                                      corner_radius=8,
                                      font=BODY_SMALL)
        filter_combo.pack(side="right", padx=(12, 0))

        refresh_btn = ctk.CTkButton(filter_frame, text="🔄",
                                   width=36,
                                   height=36,
                                   corner_radius=8,
                                   fg_color=self.colors['secondary'],
                                   text_color=self.colors['text_primary'],
                                   hover_color=self.colors['surface'],
                                   font=BODY_SMALL)
        refresh_btn.pack(side="right")

        # Logs table
        logs_frame = ctk.CTkFrame(self.content_frame,
                                 fg_color=self.colors['card'],
                                 corner_radius=16)
        logs_frame.pack(fill="both", expand=True)

        # Table header
        header_frame = ctk.CTkFrame(logs_frame,
                                   fg_color=self.colors['surface'],
                                   corner_radius=16,
                                   height=50)
        header_frame.pack(fill="x", padx=1, pady=(1, 0))
        header_frame.pack_propagate(False)

        headers = ["Time", "Activity", "Details", "Status"]
        header_widths = [150, 200, 300, 100]

        for i, (header, width) in enumerate(zip(headers, header_widths)):
            header_label = ctk.CTkLabel(header_frame, text=header,
                                       font=BODY_MEDIUM,
                                       text_color=self.colors['text_primary'])
            header_label.pack(side="left", padx=(20 if i == 0 else 0, 20), pady=15)

        # Scrollable logs content
        logs_scroll = ctk.CTkScrollableFrame(logs_frame,
                                            fg_color="transparent")
        logs_scroll.pack(fill="both", expand=True, padx=1, pady=(0, 1))

        # Sample log entries
        log_entries = [
            ("2024-01-15 14:30", "Email Sent", "Sent to john@example.com: Project Update", "✅ Success"),
            ("2024-01-15 14:25", "AI Generated", "Generated email content for project proposal", "✅ Success"),
            ("2024-01-15 14:20", "Folder Cleaned", "Downloads folder: 15 files removed", "✅ Success"),
            ("2024-01-15 14:15", "Bulk Email", "Campaign sent to 50 recipients", "✅ Success"),
            ("2024-01-15 14:10", "Email Sent", "Sent to sarah@example.com: Meeting Reminder", "✅ Success"),
            ("2024-01-15 14:05", "Folder Cleaned", "Desktop cleanup: 8 files organized", "✅ Success"),
            ("2024-01-15 14:00", "AI Generated", "Generated follow-up email template", "✅ Success"),
            ("2024-01-15 13:55", "Email Sent", "Failed to send to invalid@email", "❌ Failed"),
        ]

        for i, (time, activity, details, status) in enumerate(log_entries):
            self.create_log_entry(logs_scroll, time, activity, details, status, i % 2 == 0)

    def create_log_entry(self, parent, time, activity, details, status, is_even):
        """Create a log entry row"""
        row_color = self.colors['surface'] if is_even else "transparent"

        row_frame = ctk.CTkFrame(parent,
                                fg_color=row_color,
                                corner_radius=8,
                                height=60)
        row_frame.pack(fill="x", padx=8, pady=2)
        row_frame.pack_propagate(False)

        content_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=12)

        # Time
        time_label = ctk.CTkLabel(content_frame, text=time,
                                 font=BODY_SMALL,
                                 text_color=self.colors['text_secondary'],
                                 width=150)
        time_label.pack(side="left")

        # Activity
        activity_label = ctk.CTkLabel(content_frame, text=activity,
                                     font=BODY_MEDIUM,
                                     text_color=self.colors['text_primary'],
                                     width=200)
        activity_label.pack(side="left")

        # Details
        details_label = ctk.CTkLabel(content_frame, text=details,
                                    font=BODY_SMALL,
                                    text_color=self.colors['text_secondary'],
                                    width=300)
        details_label.pack(side="left")

        # Status
        status_color = self.colors['success'] if "Success" in status else self.colors['error']
        status_label = ctk.CTkLabel(content_frame, text=status,
                                   font=BODY_SMALL,
                                   text_color=status_color,
                                   width=100)
        status_label.pack(side="left")

    def setup_settings_view(self):
        """Setup the settings view"""
        # Settings title
        title_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        title_frame.pack(fill="x", pady=(0, 24))

        title = ctk.CTkLabel(title_frame, text="Settings",
                            font=HEADING_MEDIUM,
                            text_color=self.colors['text_primary'])
        title.pack(anchor="w")

        # Settings sections
        # API Configuration
        api_section = ctk.CTkFrame(self.content_frame,
                                  fg_color=self.colors['card'],
                                  corner_radius=16)
        api_section.pack(fill="x", pady=(0, 20))

        api_content = ctk.CTkFrame(api_section, fg_color="transparent")
        api_content.pack(fill="x", padx=24, pady=24)

        api_title = ctk.CTkLabel(api_content, text="🤖 AI Configuration",
                                font=HEADING_SMALL,
                                text_color=self.colors['text_primary'])
        api_title.pack(anchor="w", pady=(0, 16))

        # Gemini API Key
        api_label = ctk.CTkLabel(api_content, text="Gemini API Key",
                                font=BODY_MEDIUM,
                                text_color=self.colors['text_primary'])
        api_label.pack(anchor="w", pady=(0, 6))

        self.api_key_entry = ctk.CTkEntry(api_content,
                                         placeholder_text="Enter your Gemini API key",
                                         show="*",
                                         height=44,
                                         corner_radius=12,
                                         border_width=1,
                                         border_color=self.colors['border'],
                                         fg_color=self.colors['surface'],
                                         font=BODY_MEDIUM)
        self.api_key_entry.pack(fill="x", pady=(0, 12))

        api_help = ctk.CTkLabel(api_content,
                               text="Get your API key from Google AI Studio (https://makersuite.google.com/app/apikey)",
                               font=BODY_SMALL,
                               text_color=self.colors['text_secondary'])
        api_help.pack(anchor="w", pady=(0, 16))

        # Email Configuration
        email_section = ctk.CTkFrame(self.content_frame,
                                    fg_color=self.colors['card'],
                                    corner_radius=16)
        email_section.pack(fill="x", pady=(0, 20))

        email_content = ctk.CTkFrame(email_section, fg_color="transparent")
        email_content.pack(fill="x", padx=24, pady=24)

        email_title = ctk.CTkLabel(email_content, text="📧 Email Configuration",
                                  font=HEADING_SMALL,
                                  text_color=self.colors['text_primary'])
        email_title.pack(anchor="w", pady=(0, 16))

        # Default Gmail
        gmail_label = ctk.CTkLabel(email_content, text="Default Gmail Account",
                                  font=BODY_MEDIUM,
                                  text_color=self.colors['text_primary'])
        gmail_label.pack(anchor="w", pady=(0, 6))

        self.default_gmail_entry = ctk.CTkEntry(email_content,
                                               placeholder_text="your.email@gmail.com",
                                               height=44,
                                               corner_radius=12,
                                               border_width=1,
                                               border_color=self.colors['border'],
                                               fg_color=self.colors['surface'],
                                               font=BODY_MEDIUM)
        self.default_gmail_entry.pack(fill="x", pady=(0, 16))

        # Save button
        save_btn = ctk.CTkButton(self.content_frame, text="💾 Save Settings",
                                height=44,
                                corner_radius=12,
                                fg_color=self.colors['primary'],
                                hover_color=self.colors['primary_hover'],
                                font=BUTTON,
                                command=self.save_settings)
        save_btn.pack(anchor="w")

        # Load current settings
        self.load_settings()

    def load_settings(self):
        """Load current settings"""
        if hasattr(self, 'api_key_entry'):
            api_key = self.db.get_setting(self.app.current_user_id, 'gemini_api_key', '')
            if api_key:
                self.api_key_entry.insert(0, api_key)

        if hasattr(self, 'default_gmail_entry'):
            default_gmail = self.db.get_setting(self.app.current_user_id, 'default_gmail', '')
            if default_gmail:
                self.default_gmail_entry.insert(0, default_gmail)

    def save_settings(self):
        """Save settings"""
        if hasattr(self, 'api_key_entry'):
            api_key = self.api_key_entry.get().strip()
            if api_key:
                self.db.save_setting(self.app.current_user_id, 'gemini_api_key', api_key)
                self.gemini_ai.api_key = api_key

        if hasattr(self, 'default_gmail_entry'):
            default_gmail = self.default_gmail_entry.get().strip()
            if default_gmail:
                self.db.save_setting(self.app.current_user_id, 'default_gmail', default_gmail)

        messagebox.showinfo("Settings", "Settings saved successfully!")

    def browse_recipients_file(self):
        """Browse for recipients CSV file"""
        filename = filedialog.askopenfilename(
            title="Select Recipients File",
            filetypes=[("CSV files", "*.csv"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            self.recipients_file.delete(0, "end")
            self.recipients_file.insert(0, filename)

    def browse_cleanup_folder(self):
        """Browse for folder to cleanup"""
        folder = filedialog.askdirectory(title="Select Folder to Clean")
        if folder:
            self.cleanup_path.delete(0, "end")
            self.cleanup_path.insert(0, folder)

    def schedule_cleanup(self):
        """Schedule a cleanup task"""
        path = self.cleanup_path.get().strip()
        interval = self.cleanup_interval.get()

        if not path:
            messagebox.showerror("Error", "Please select a folder to clean")
            return

        if not os.path.exists(path):
            messagebox.showerror("Error", "Selected folder does not exist")
            return

        # Add to scheduled tasks (simplified implementation)
        messagebox.showinfo("Success", f"Cleanup scheduled for {path} ({interval})")

        # Clear form
        self.cleanup_path.delete(0, "end")
        self.cleanup_interval.set("Daily")

    def cleanup_now(self):
        """Perform immediate cleanup"""
        path = self.cleanup_path.get().strip()

        if not path:
            messagebox.showerror("Error", "Please select a folder to clean")
            return

        if not os.path.exists(path):
            messagebox.showerror("Error", "Selected folder does not exist")
            return

        # Show cleanup options dialog
        cleanup_dialog = CleanupOptionsDialog(self, path)
        self.wait_window(cleanup_dialog)

        if hasattr(cleanup_dialog, 'result') and cleanup_dialog.result:
            options = cleanup_dialog.result
            self.perform_cleanup(path, options)

    def perform_cleanup(self, path, options):
        """Perform the actual cleanup based on selected options"""
        try:
            files_deleted = 0
            folders_deleted = 0
            total_size_freed = 0
            errors = []

            # Get all items in the directory
            items = []
            for item in os.listdir(path):
                item_path = os.path.join(path, item)
                try:
                    stat = os.stat(item_path)
                    items.append({
                        'path': item_path,
                        'name': item,
                        'is_file': os.path.isfile(item_path),
                        'size': stat.st_size,
                        'modified': stat.st_mtime,
                        'age_days': (time.time() - stat.st_mtime) / (24 * 3600)
                    })
                except Exception as e:
                    errors.append(f"Error accessing {item}: {str(e)}")

            # Apply cleanup filters
            items_to_delete = []

            for item in items:
                should_delete = False

                # Check age filter
                if options['delete_old_files'] and item['age_days'] > options['days_old']:
                    should_delete = True

                # Check file type filters
                if item['is_file']:
                    file_ext = os.path.splitext(item['name'])[1].lower()

                    if options['delete_temp_files'] and file_ext in ['.tmp', '.temp', '.cache']:
                        should_delete = True

                    if options['delete_log_files'] and file_ext in ['.log', '.txt'] and 'log' in item['name'].lower():
                        should_delete = True

                    if options['delete_large_files'] and item['size'] > options['large_file_size'] * 1024 * 1024:
                        should_delete = True

                # Check empty folders
                elif options['delete_empty_folders']:
                    try:
                        if not os.listdir(item['path']):  # Empty folder
                            should_delete = True
                    except:
                        pass

                if should_delete:
                    items_to_delete.append(item)

            # Confirm deletion
            if not items_to_delete:
                messagebox.showinfo("Cleanup Complete", "No files found matching the cleanup criteria.")
                return

            # Show confirmation dialog
            file_list = "\n".join([f"• {item['name']}" for item in items_to_delete[:10]])
            if len(items_to_delete) > 10:
                file_list += f"\n... and {len(items_to_delete) - 10} more items"

            confirm_msg = f"Are you sure you want to delete {len(items_to_delete)} items?\n\n{file_list}"

            if not messagebox.askyesno("Confirm Deletion", confirm_msg):
                return

            # Perform deletion
            for item in items_to_delete:
                try:
                    if item['is_file']:
                        os.remove(item['path'])
                        files_deleted += 1
                        total_size_freed += item['size']
                    else:
                        shutil.rmtree(item['path'])
                        folders_deleted += 1
                except Exception as e:
                    errors.append(f"Error deleting {item['name']}: {str(e)}")

            # Show results
            size_mb = total_size_freed / (1024 * 1024)
            result_msg = f"Cleanup completed successfully!\n\n"
            result_msg += f"Files deleted: {files_deleted}\n"
            result_msg += f"Folders deleted: {folders_deleted}\n"
            result_msg += f"Space freed: {size_mb:.2f} MB"

            if errors:
                result_msg += f"\n\nErrors encountered: {len(errors)}"
                if len(errors) <= 5:
                    result_msg += "\n" + "\n".join(errors)

            messagebox.showinfo("Cleanup Complete", result_msg)

        except Exception as e:
            messagebox.showerror("Error", f"Cleanup failed: {str(e)}")

    def generate_email(self):
        """Generate email content using AI"""
        prompt = self.prompt_entry.get().strip()
        if not prompt:
            messagebox.showerror("Error", "Please enter a prompt for email generation")
            return

        # Check if API key is configured
        if not self.gemini_ai.api_key:
            messagebox.showerror("Error", "Gemini API key not configured. Please set it in Settings.")
            return

        # Show loading message
        self.email_body.delete("1.0", "end")
        self.email_body.insert("1.0", "Generating email with AI... Please wait...")
        self.update()

        # Generate email using Gemini AI in a separate thread
        def generate_in_thread():
            generated_content = self.gemini_ai.generate_email(prompt)
            # Update UI in main thread
            self.after(0, lambda: self.update_email_body(generated_content))

        thread = threading.Thread(target=generate_in_thread, daemon=True)
        thread.start()

    def update_email_body(self, content):
        """Update email body with generated content"""
        self.email_body.delete("1.0", "end")
        self.email_body.insert("1.0", content)

    def send_single_email(self):
        """Send a single email"""
        gmail_email = self.gmail_email.get().strip()
        app_password = self.app_password.get()
        recipient = self.recipient.get().strip()
        subject = self.subject.get().strip()
        body = self.email_body.get("1.0", "end-1c")

        # Validation
        if not all([gmail_email, app_password, recipient, subject, body]):
            messagebox.showerror("Error", "Please fill in all fields")
            return

        if not Validator.validate_email(gmail_email):
            messagebox.showerror("Error", "Invalid Gmail email format")
            return

        if not Validator.validate_email(recipient):
            messagebox.showerror("Error", "Invalid recipient email format")
            return

        # Disable send button
        send_btn = None
        for widget in self.winfo_children():
            if hasattr(widget, 'winfo_children'):
                for child in widget.winfo_children():
                    if isinstance(child, ctk.CTkButton) and "Send Email" in child.cget("text"):
                        send_btn = child
                        break

        if send_btn:
            send_btn.configure(text="Sending...", state="disabled")
        self.update()

        def send_in_thread():
            success, message = self.email_sender.send_email(gmail_email, app_password,
                                                           recipient, subject, body)
            # Update UI in main thread
            self.after(0, lambda: self.handle_send_result(success, message, recipient, subject, send_btn))

        thread = threading.Thread(target=send_in_thread, daemon=True)
        thread.start()

    def handle_send_result(self, success, message, recipient, subject, send_btn=None):
        """Handle email send result"""
        if send_btn:
            send_btn.configure(text="📧 Send Email", state="normal")

        if success:
            messagebox.showinfo("Success", message)
            # Clear form optionally
            if messagebox.askyesno("Clear Form", "Email sent successfully! Clear the form for next email?"):
                self.recipient.delete(0, "end")
                self.subject.delete(0, "end")
                self.email_body.delete("1.0", "end")
                self.prompt_entry.delete(0, "end")
        else:
            messagebox.showerror("Error", message)

    def send_bulk_emails(self):
        """Send bulk emails"""
        messagebox.showinfo("Info", "Bulk email functionality is not fully implemented in this demo.")

    def browse_recipients_file(self):
        """Browse for recipients file"""
        file_path = filedialog.askopenfilename(
            title="Select Recipients File",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                    if hasattr(self, 'bulk_recipients'):
                        self.bulk_recipients.delete("1.0", "end")
                        self.bulk_recipients.insert("1.0", content)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to read file: {str(e)}")

    def browse_cleanup_folder(self):
        """Browse for cleanup folder"""
        folder = filedialog.askdirectory(title="Select folder to clean")
        if folder and hasattr(self, 'cleanup_folder_path'):
            self.cleanup_folder_path.delete(0, "end")
            self.cleanup_folder_path.insert(0, folder)

    def schedule_cleanup(self):
        """Schedule cleanup task"""
        messagebox.showinfo("Info", "Cleanup scheduling functionality is not fully implemented in this demo.")

    def cleanup_now(self):
        """Start immediate cleanup"""
        messagebox.showinfo("Info", "Immediate cleanup functionality is not fully implemented in this demo.")

    def save_settings(self):
        """Save application settings"""
        messagebox.showinfo("Info", "Settings saved successfully!")

    def test_gmail_credentials(self):
        """Test Gmail credentials"""
        if hasattr(self, 'gmail_email') and hasattr(self, 'app_password'):
            email = self.gmail_email.get().strip()
            password = self.app_password.get()

            if not email or not password:
                messagebox.showerror("Error", "Please enter both email and password")
                return

            success, message = Validator.validate_gmail_credentials(email, password)
            if success:
                messagebox.showinfo("Success", "Gmail credentials are valid!")
            else:
                messagebox.showerror("Error", message)
        else:
            messagebox.showerror("Error", "Gmail credentials fields not found")

    def validate_bulk_recipients(self):
        """Validate bulk email recipients"""
        messagebox.showinfo("Info", "Recipient validation functionality is not fully implemented in this demo.")

    def browse_folder(self):
        """Browse for folder"""
        folder = filedialog.askdirectory(title="Select folder")
        if folder:
            messagebox.showinfo("Info", f"Selected folder: {folder}")

    def validate_folder(self):
        """Validate selected folder"""
        messagebox.showinfo("Info", "Folder validation functionality is not fully implemented in this demo.")

    def start_cleanup(self):
        """Start cleanup process"""
        messagebox.showinfo("Info", "Cleanup start functionality is not fully implemented in this demo.")

    def stop_cleanup(self):
        """Stop cleanup process"""
        messagebox.showinfo("Info", "Cleanup stop functionality is not fully implemented in this demo.")

    def open_gmail_guide(self):
        """Open Gmail setup guide"""
        import os
        import subprocess
        import platform

        guide_path = "GMAIL_SETUP_GUIDE.md"

        if os.path.exists(guide_path):
            try:
                if platform.system() == "Windows":
                    os.startfile(guide_path)
                elif platform.system() == "Darwin":  # macOS
                    subprocess.run(["open", guide_path])
                else:  # Linux
                    subprocess.run(["xdg-open", guide_path])
            except Exception as e:
                messagebox.showerror("Error", f"Could not open guide file: {str(e)}")
        else:
            # Show guide content in a popup window
            self.show_gmail_guide_popup()

    def show_gmail_guide_popup(self):
        """Show Gmail setup guide in a popup window"""
        guide_window = ctk.CTkToplevel(self)
        guide_window.title("Gmail App Password Setup Guide")
        guide_window.geometry("600x500")
        guide_window.transient(self)
        guide_window.grab_set()

        # Scrollable text widget
        text_widget = ctk.CTkTextbox(guide_window, wrap="word")
        text_widget.pack(fill="both", expand=True, padx=20, pady=20)

        guide_content = """Gmail App Password Setup Guide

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

        text_widget.insert("1.0", guide_content)
        text_widget.configure(state="disabled")

        # Close button
        close_btn = ctk.CTkButton(guide_window, text="Close", command=guide_window.destroy)
        close_btn.pack(pady=(0, 20))

class CleanupOptionsDialog(ctk.CTkToplevel):
    def __init__(self, parent, folder_path):
        super().__init__(parent)
        self.folder_path = folder_path
        self.result = None

        self.title("Cleanup Options")
        self.geometry("500x600")
        self.resizable(False, False)

        # Center the window
        self.transient(parent)
        self.grab_set()

        self.setup_ui()

    def setup_ui(self):
        # Main frame
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Title
        title = ctk.CTkLabel(main_frame, text="Folder Cleanup Options",
                            font=ctk.CTkFont(size=20, weight="bold"))
        title.pack(pady=(0, 20))

        # Folder info
        folder_label = ctk.CTkLabel(main_frame, text=f"Cleaning: {self.folder_path}",
                                   font=ctk.CTkFont(size=12),
                                   wraplength=450)
        folder_label.pack(pady=(0, 20))

        # Options frame
        options_frame = ctk.CTkFrame(main_frame)
        options_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Age-based cleanup
        self.delete_old_var = ctk.BooleanVar(value=True)
        age_cb = ctk.CTkCheckBox(options_frame, text="Delete files older than:",
                                variable=self.delete_old_var)
        age_cb.pack(anchor="w", padx=20, pady=(20, 5))

        age_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        age_frame.pack(fill="x", padx=40, pady=(0, 15))

        self.days_entry = ctk.CTkEntry(age_frame, width=80, placeholder_text="7")
        self.days_entry.pack(side="left")
        self.days_entry.insert(0, "7")

        days_label = ctk.CTkLabel(age_frame, text="days")
        days_label.pack(side="left", padx=(10, 0))

        # File type cleanup
        self.delete_temp_var = ctk.BooleanVar(value=True)
        temp_cb = ctk.CTkCheckBox(options_frame, text="Delete temporary files (.tmp, .temp, .cache)",
                                 variable=self.delete_temp_var)
        temp_cb.pack(anchor="w", padx=20, pady=5)

        self.delete_log_var = ctk.BooleanVar(value=False)
        log_cb = ctk.CTkCheckBox(options_frame, text="Delete log files (.log, .txt with 'log' in name)",
                                variable=self.delete_log_var)
        log_cb.pack(anchor="w", padx=20, pady=5)

        # Large files
        self.delete_large_var = ctk.BooleanVar(value=False)
        large_cb = ctk.CTkCheckBox(options_frame, text="Delete files larger than:",
                                  variable=self.delete_large_var)
        large_cb.pack(anchor="w", padx=20, pady=(15, 5))

        large_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        large_frame.pack(fill="x", padx=40, pady=(0, 15))

        self.size_entry = ctk.CTkEntry(large_frame, width=80, placeholder_text="100")
        self.size_entry.pack(side="left")
        self.size_entry.insert(0, "100")

        size_label = ctk.CTkLabel(large_frame, text="MB")
        size_label.pack(side="left", padx=(10, 0))

        # Empty folders
        self.delete_empty_var = ctk.BooleanVar(value=True)
        empty_cb = ctk.CTkCheckBox(options_frame, text="Delete empty folders",
                                  variable=self.delete_empty_var)
        empty_cb.pack(anchor="w", padx=20, pady=5)

        # Warning
        warning_label = ctk.CTkLabel(options_frame,
                                    text="⚠️ Warning: Deleted files cannot be recovered. Please review carefully.",
                                    font=ctk.CTkFont(size=11),
                                    text_color="#ef4444")
        warning_label.pack(pady=(20, 10))

        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(fill="x")

        cancel_btn = ctk.CTkButton(button_frame, text="Cancel",
                                  fg_color="transparent",
                                  border_width=1,
                                  command=self.cancel)
        cancel_btn.pack(side="right", padx=(10, 0))

        cleanup_btn = ctk.CTkButton(button_frame, text="Start Cleanup",
                                   command=self.start_cleanup)
        cleanup_btn.pack(side="right")

    def start_cleanup(self):
        """Collect options and start cleanup"""
        try:
            days_old = int(self.days_entry.get() or "7")
            large_size = int(self.size_entry.get() or "100")
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers for days and file size.")
            return

        self.result = {
            'delete_old_files': self.delete_old_var.get(),
            'days_old': days_old,
            'delete_temp_files': self.delete_temp_var.get(),
            'delete_log_files': self.delete_log_var.get(),
            'delete_large_files': self.delete_large_var.get(),
            'large_file_size': large_size,
            'delete_empty_folders': self.delete_empty_var.get()
        }

        self.destroy()

    def cancel(self):
        """Cancel cleanup"""
        self.result = None
        self.destroy()

    def setup_single_email_tab(self):
        tab = self.tabview.tab("Single Email")
        
        # Main container
        container = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Gmail settings section
        gmail_frame = ctk.CTkFrame(container, fg_color="#ffffff", corner_radius=10)
        gmail_frame.pack(fill="x", pady=(0, 20))
        
        gmail_title = ctk.CTkLabel(gmail_frame, text="Gmail Settings", 
                                  font=ctk.CTkFont(size=18, weight="bold"))
        gmail_title.pack(anchor="w", padx=20, pady=(15, 10))
        
        # Gmail email
        email_label = ctk.CTkLabel(gmail_frame, text="Gmail Email:")
        email_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.gmail_email = ctk.CTkEntry(gmail_frame, placeholder_text="your.email@gmail.com")
        self.gmail_email.pack(fill="x", padx=20, pady=(5, 10))
        self.gmail_email.bind("<KeyRelease>", self.validate_email_field)
        
        # App password
        password_label = ctk.CTkLabel(gmail_frame, text="App Password:")
        password_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.app_password = ctk.CTkEntry(gmail_frame, placeholder_text="Your Gmail App Password", show="*")
        self.app_password.pack(fill="x", padx=20, pady=(5, 10))
        
        # Test credentials button
        test_cred_btn = ctk.CTkButton(gmail_frame, text="Test Gmail Connection", 
                                     height=35,
                                     command=self.test_gmail_credentials)
        test_cred_btn.pack(padx=20, pady=(0, 15))
        
        # Email composition section
        compose_frame = ctk.CTkFrame(container, fg_color="#ffffff", corner_radius=10)
        compose_frame.pack(fill="x", pady=(0, 20))
        
        compose_title = ctk.CTkLabel(compose_frame, text="Compose Email", 
                                    font=ctk.CTkFont(size=18, weight="bold"))
        compose_title.pack(anchor="w", padx=20, pady=(15, 10))
        
        # Two-column layout
        columns_frame = ctk.CTkFrame(compose_frame, fg_color="transparent")
        columns_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        left_column = ctk.CTkFrame(columns_frame, fg_color="transparent")
        left_column.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        right_column = ctk.CTkFrame(columns_frame, fg_color="transparent")
        right_column.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        # Recipient
        recipient_label = ctk.CTkLabel(left_column, text="Recipient:")
        recipient_label.pack(anchor="w", pady=(5, 0))
        
        self.recipient = ctk.CTkEntry(left_column, placeholder_text="recipient@example.com")
        self.recipient.pack(fill="x", pady=(5, 10))
        self.recipient.bind("<KeyRelease>", self.validate_email_field)
        
        # Subject
        subject_label = ctk.CTkLabel(right_column, text="Subject:")
        subject_label.pack(anchor="w", pady=(5, 0))
        
        self.subject = ctk.CTkEntry(right_column, placeholder_text="Email subject")
        self.subject.pack(fill="x", pady=(5, 10))
        
        # AI prompt
        prompt_label = ctk.CTkLabel(compose_frame, text="AI Prompt (for email generation):")
        prompt_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.prompt_entry = ctk.CTkEntry(compose_frame, placeholder_text="Describe what you want the email to be about...")
        self.prompt_entry.pack(fill="x", padx=20, pady=(5, 10))
        
        # Generate button
        generate_btn = ctk.CTkButton(compose_frame, text="🤖 Generate with AI", 
                                    command=self.generate_email)
        generate_btn.pack(padx=20, pady=(0, 10))
        
        # Email body
        body_label = ctk.CTkLabel(compose_frame, text="Email Body:")
        body_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.email_body = ctk.CTkTextbox(compose_frame, height=200)
        self.email_body.pack(fill="x", padx=20, pady=(5, 15))
        
        # Send button
        self.send_btn = ctk.CTkButton(compose_frame, text="📧 Send Email", 
                                     height=40,
                                     font=ctk.CTkFont(size=16, weight="bold"),
                                     command=self.send_single_email)
        self.send_btn.pack(padx=20, pady=(0, 15))
    
    def setup_bulk_email_tab(self):
        tab = self.tabview.tab("Bulk Email")
        
        container = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Gmail settings
        gmail_frame = ctk.CTkFrame(container, fg_color="#ffffff", corner_radius=10)
        gmail_frame.pack(fill="x", pady=(0, 20))
        
        gmail_title = ctk.CTkLabel(gmail_frame, text="Gmail Settings", 
                                  font=ctk.CTkFont(size=18, weight="bold"))
        gmail_title.pack(anchor="w", padx=20, pady=(15, 10))
        
        email_label = ctk.CTkLabel(gmail_frame, text="Gmail Email:")
        email_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.bulk_gmail_email = ctk.CTkEntry(gmail_frame, placeholder_text="your.email@gmail.com")
        self.bulk_gmail_email.pack(fill="x", padx=20, pady=(5, 10))
        
        password_label = ctk.CTkLabel(gmail_frame, text="App Password:")
        password_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.bulk_app_password = ctk.CTkEntry(gmail_frame, placeholder_text="Your Gmail App Password", show="*")
        self.bulk_app_password.pack(fill="x", padx=20, pady=(5, 15))
        
        # Bulk email section
        bulk_frame = ctk.CTkFrame(container, fg_color="#ffffff", corner_radius=10)
        bulk_frame.pack(fill="x")
        
        bulk_title = ctk.CTkLabel(bulk_frame, text="Bulk Email", 
                                 font=ctk.CTkFont(size=18, weight="bold"))
        bulk_title.pack(anchor="w", padx=20, pady=(15, 10))
        
        # Recipients
        recipients_label = ctk.CTkLabel(bulk_frame, text="Recipients (one per line):")
        recipients_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.bulk_recipients = ctk.CTkTextbox(bulk_frame, height=150)
        self.bulk_recipients.pack(fill="x", padx=20, pady=(5, 10))
        
        # Validate recipients button
        validate_btn = ctk.CTkButton(bulk_frame, text="Validate Recipients", 
                                    height=30,
                                    command=self.validate_bulk_recipients)
        validate_btn.pack(padx=20, pady=(0, 10))
        
        # Subject
        bulk_subject_label = ctk.CTkLabel(bulk_frame, text="Subject:")
        bulk_subject_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.bulk_subject = ctk.CTkEntry(bulk_frame, placeholder_text="Email subject")
        self.bulk_subject.pack(fill="x", padx=20, pady=(5, 10))
        
        # Message
        bulk_message_label = ctk.CTkLabel(bulk_frame, text="Message:")
        bulk_message_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.bulk_message = ctk.CTkTextbox(bulk_frame, height=200)
        self.bulk_message.pack(fill="x", padx=20, pady=(5, 15))
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(bulk_frame)
        self.progress_bar.pack(fill="x", padx=20, pady=(0, 10))
        self.progress_bar.set(0)
        
        # Progress label
        self.progress_label = ctk.CTkLabel(bulk_frame, text="")
        self.progress_label.pack(padx=20, pady=(0, 15))
        
        # Send button
        self.send_bulk_btn = ctk.CTkButton(bulk_frame, text="📧 Send Bulk Emails", 
                                          height=40,
                                          font=ctk.CTkFont(size=16, weight="bold"),
                                          command=self.send_bulk_emails)
        self.send_bulk_btn.pack(padx=20, pady=(0, 15))
    
    def setup_cleanup_tab(self):
        tab = self.tabview.tab("Folder Cleanup")
        
        container = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Cleanup settings
        settings_frame = ctk.CTkFrame(container, fg_color="#ffffff", corner_radius=10)
        settings_frame.pack(fill="x", pady=(0, 20))
        
        settings_title = ctk.CTkLabel(settings_frame, text="Folder Cleanup Settings", 
                                     font=ctk.CTkFont(size=18, weight="bold"))
        settings_title.pack(anchor="w", padx=20, pady=(15, 10))
        
        # Folder path
        path_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        path_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        path_label = ctk.CTkLabel(path_frame, text="Folder Path:")
        path_label.pack(anchor="w", pady=(5, 0))
        
        path_input_frame = ctk.CTkFrame(path_frame, fg_color="transparent")
        path_input_frame.pack(fill="x", pady=(5, 0))
        
        self.folder_path = ctk.CTkEntry(path_input_frame, placeholder_text="Select folder to clean...")
        self.folder_path.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        browse_btn = ctk.CTkButton(path_input_frame, text="Browse", width=80,
                                  command=self.browse_folder)
        browse_btn.pack(side="right")
        
        # Validate folder button
        validate_folder_btn = ctk.CTkButton(settings_frame, text="Validate Folder", 
                                           height=30,
                                           command=self.validate_folder)
        validate_folder_btn.pack(padx=20, pady=(0, 10))
        
        # Interval
        interval_label = ctk.CTkLabel(settings_frame, text="Cleanup Interval (hours):")
        interval_label.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.cleanup_interval = ctk.CTkEntry(settings_frame, placeholder_text="24")
        self.cleanup_interval.pack(fill="x", padx=20, pady=(5, 15))
        
        # Control buttons
        control_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        control_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        self.start_btn = ctk.CTkButton(control_frame, text="🚀 Start Cleanup", 
                                      fg_color="#27ae60", hover_color="#229954",
                                      command=self.start_cleanup)
        self.start_btn.pack(side="left", padx=(0, 10))
        
        self.stop_btn = ctk.CTkButton(control_frame, text="⏹️ Stop Cleanup", 
                                     fg_color="#e74c3c", hover_color="#c0392b",
                                     command=self.stop_cleanup)
        self.stop_btn.pack(side="left")
        
        # Active cleanups
        active_frame = ctk.CTkFrame(container, fg_color="#ffffff", corner_radius=10)
        active_frame.pack(fill="both", expand=True)
        
        active_title = ctk.CTkLabel(active_frame, text="Active Cleanup Tasks", 
                                   font=ctk.CTkFont(size=18, weight="bold"))
        active_title.pack(anchor="w", padx=20, pady=(15, 10))
        
        # Treeview for active tasks
        tree_frame = ctk.CTkFrame(active_frame, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        
        # Create treeview with scrollbar
        tree_container = tk.Frame(tree_frame, bg="#ffffff")
        tree_container.pack(fill="both", expand=True)
        
        self.cleanup_tree = ttk.Treeview(tree_container, 
                                        columns=("Path", "Interval", "Status", "Last Run"),
                                        show="headings",
                                        height=8)
        
        # Define headings
        self.cleanup_tree.heading("Path", text="Folder Path")
        self.cleanup_tree.heading("Interval", text="Interval (hrs)")
        self.cleanup_tree.heading("Status", text="Status")
        self.cleanup_tree.heading("Last Run", text="Last Run")
        
        # Column widths
        self.cleanup_tree.column("Path", width=250)
        self.cleanup_tree.column("Interval", width=100)
        self.cleanup_tree.column("Status", width=100)
        self.cleanup_tree.column("Last Run", width=150)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.cleanup_tree.yview)
        self.cleanup_tree.configure(yscrollcommand=scrollbar.set)
        
        self.cleanup_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def validate_email_field(self, event=None):
        """Real-time email validation"""
        widget = event.widget if event else None
        if widget:
            email = widget.get().strip()
            if email and not Validator.validate_email(email):
                widget.configure(border_color="#e74c3c")
            else:
                widget.configure(border_color="#e1e8ed")
    
    def test_gmail_credentials(self):
        """Test Gmail connection"""
        gmail_email = self.gmail_email.get().strip()
        app_password = self.app_password.get()
        
        if not gmail_email or not app_password:
            messagebox.showerror("Error", "Please enter both Gmail email and app password")
            return
        
        if not Validator.validate_email(gmail_email):
            messagebox.showerror("Error", "Invalid Gmail email format")
            return
        
        # Show testing progress
        original_text = None
        for widget in self.winfo_children():
            if hasattr(widget, 'winfo_children'):
                for child in widget.winfo_children():
                    if hasattr(child, 'winfo_children'):
                        for grandchild in child.winfo_children():
                            if isinstance(grandchild, ctk.CTkButton) and "Test Gmail" in grandchild.cget("text"):
                                original_text = grandchild.cget("text")
                                grandchild.configure(text="Testing...", state="disabled")
                                self.update()
                                break
        
        success, message = Validator.validate_gmail_credentials(gmail_email, app_password)
        
        # Restore button
        if original_text:
            for widget in self.winfo_children():
                if hasattr(widget, 'winfo_children'):
                    for child in widget.winfo_children():
                        if hasattr(child, 'winfo_children'):
                            for grandchild in child.winfo_children():
                                if isinstance(grandchild, ctk.CTkButton) and "Testing..." in grandchild.cget("text"):
                                    grandchild.configure(text=original_text, state="normal")
                                    break
        
        if success:
            messagebox.showinfo("Success", message)
        else:
            messagebox.showerror("Error", message)
    
    def validate_bulk_recipients(self):
        """Validate all bulk email recipients"""
        recipients_text = self.bulk_recipients.get("1.0", "end-1c").strip()
        if not recipients_text:
            messagebox.showerror("Error", "Please enter at least one recipient")
            return
        
        recipients = [email.strip() for email in recipients_text.split('\n') if email.strip()]
        invalid_emails = []
        
        for email in recipients:
            if not Validator.validate_email(email):
                invalid_emails.append(email)
        
        if invalid_emails:
            messagebox.showerror("Invalid Recipients", 
                               f"The following email addresses are invalid:\n\n" + 
                               '\n'.join(invalid_emails[:10]) + 
                               (f"\n... and {len(invalid_emails) - 10} more" if len(invalid_emails) > 10 else ""))
        else:
            messagebox.showinfo("Validation Success", 
                               f"All {len(recipients)} email addresses are valid!")
    
    def validate_folder(self):
        """Validate selected folder"""
        folder_path = self.folder_path.get().strip()
        success, message = Validator.validate_folder_path(folder_path)
        
        if success:
            messagebox.showinfo("Validation Success", message)
        else:
            messagebox.showerror("Validation Error", message)
    
    def browse_folder(self):
        folder = filedialog.askdirectory(title="Select folder to clean")
        if folder:
            self.folder_path.delete(0, "end")
            self.folder_path.insert(0, folder)
    

    
    def send_single_email(self):
        gmail_email = self.gmail_email.get().strip()
        app_password = self.app_password.get()
        recipient = self.recipient.get().strip()
        subject = self.subject.get().strip()
        body = self.email_body.get("1.0", "end-1c")
        
        # Validation
        if not all([gmail_email, app_password, recipient, subject, body]):
            messagebox.showerror("Error", "Please fill in all fields")
            return
        
        if not Validator.validate_email(gmail_email):
            messagebox.showerror("Error", "Invalid Gmail email format")
            return
        
        if not Validator.validate_email(recipient):
            messagebox.showerror("Error", "Invalid recipient email format")
            return
        
        # Disable send button
        self.send_btn.configure(text="Sending...", state="disabled")
        self.update()
        
        def send_in_thread():
            success, message = self.email_sender.send_email(gmail_email, app_password, 
                                                           recipient, subject, body)
            # Update UI in main thread
            self.after(0, lambda: self.handle_send_result(success, message, recipient, subject))
        
        thread = threading.Thread(target=send_in_thread, daemon=True)
        thread.start()
    
    def handle_send_result(self, success, message, recipient, subject):
        """Handle email send result"""
        self.send_btn.configure(text="📧 Send Email", state="normal")
        
        if success:
            messagebox.showinfo("Success", message)
            self.log_email(recipient, subject, "sent")
            # Clear form optionally
            if messagebox.askyesno("Clear Form", "Email sent successfully! Clear the form for next email?"):
                self.recipient.delete(0, "end")
                self.subject.delete(0, "end")
                self.email_body.delete("1.0", "end")
                self.prompt_entry.delete(0, "end")
        else:
            messagebox.showerror("Error", message)
            self.log_email(recipient, subject, "failed")
    
    def send_bulk_emails(self):
        gmail_email = self.bulk_gmail_email.get().strip()
        app_password = self.bulk_app_password.get()
        recipients_text = self.bulk_recipients.get("1.0", "end-1c").strip()
        subject = self.bulk_subject.get().strip()
        message = self.bulk_message.get("1.0", "end-1c")
        
        # Validation
        if not all([gmail_email, app_password, recipients_text, subject, message]):
            messagebox.showerror("Error", "Please fill in all fields")
            return
        
        if not Validator.validate_email(gmail_email):
            messagebox.showerror("Error", "Invalid Gmail email format")
            return
        
        recipients = [email.strip() for email in recipients_text.split('\n') if email.strip()]
        
        if not recipients:
            messagebox.showerror("Error", "Please enter at least one recipient")
            return
        
        # Validate all recipients
        invalid_emails = [email for email in recipients if not Validator.validate_email(email)]
        if invalid_emails:
            messagebox.showerror("Invalid Recipients", 
                               f"Please fix these invalid email addresses:\n" + 
                               '\n'.join(invalid_emails[:5]) + 
                               (f"\n... and {len(invalid_emails) - 5} more" if len(invalid_emails) > 5 else ""))
            return
        
        # Confirm bulk send
        if not messagebox.askyesno("Confirm Bulk Email", 
                                  f"Send email to {len(recipients)} recipients?\n\n" +
                                  "This action cannot be undone."):
            return
        
        # Disable send button and show progress
        self.send_bulk_btn.configure(text="Sending...", state="disabled")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Preparing to send...")
        self.update()
        
        def send_bulk_in_thread():
            def progress_callback(current, total):
                progress = current / total
                self.after(0, lambda: self.update_progress(current, total, progress))
            
            results = self.email_sender.send_bulk_emails(gmail_email, app_password, 
                                                       recipients, subject, message, 
                                                       progress_callback)
            
            # Update UI in main thread
            self.after(0, lambda: self.handle_bulk_send_result(results, subject))
        
        thread = threading.Thread(target=send_bulk_in_thread, daemon=True)
        thread.start()
    
    def update_progress(self, current, total, progress):
        """Update progress bar and label"""
        self.progress_bar.set(progress)
        self.progress_label.configure(text=f"Sent {current}/{total} emails")
        self.update()
    
    def handle_bulk_send_result(self, results, subject):
        """Handle bulk email send results"""
        self.send_bulk_btn.configure(text="📧 Send Bulk Emails", state="normal")
        self.progress_bar.set(1.0)
        
        success_count = sum(1 for _, success, _ in results if success)
        failed_count = len(results) - success_count
        
        # Log results
        for recipient, success, _ in results:
            status = "sent" if success else "failed"
            self.log_email(recipient, subject, status)
        
        # Show results
        result_message = f"Bulk email completed!\n\n"
        result_message += f"✅ Successfully sent: {success_count}\n"
        result_message += f"❌ Failed: {failed_count}\n"
        result_message += f"📊 Total: {len(results)}"
        
        if failed_count > 0:
            failed_emails = [recipient for recipient, success, _ in results if not success]
            result_message += f"\n\nFailed emails:\n" + '\n'.join(failed_emails[:5])
            if len(failed_emails) > 5:
                result_message += f"\n... and {len(failed_emails) - 5} more"
        
        self.progress_label.configure(text=f"Completed: {success_count}/{len(results)} sent")
        messagebox.showinfo("Bulk Email Results", result_message)
    
    def log_email(self, recipient, subject, status):
        """Log email to database"""
        try:
            cursor = self.db.conn.cursor()
            cursor.execute("INSERT INTO email_logs (user_id, recipient, subject, status) VALUES (?, ?, ?, ?)",
                         (self.app.current_user_id, recipient, subject, status))
            self.db.conn.commit()
        except Exception as e:
            logging.error(f"Failed to log email: {e}")
    
    def start_cleanup(self):
        folder_path = self.folder_path.get().strip()
        interval_text = self.cleanup_interval.get().strip()
        
        # Validation
        if not folder_path or not interval_text:
            messagebox.showerror("Error", "Please fill in all fields")
            return
        
        # Validate folder path
        success, message = Validator.validate_folder_path(folder_path)
        if not success:
            messagebox.showerror("Error", message)
            return
        
        # Validate interval
        success, message = Validator.validate_interval(interval_text)
        if not success:
            messagebox.showerror("Error", message)
            return
        
        interval_hours = float(interval_text)
        
        # Create unique task ID
        task_id = f"cleanup_{int(time.time())}"
        
        # Callback for cleanup updates
        def cleanup_callback(task_id, success, message, files_deleted):
            self.after(0, lambda: self.update_cleanup_status(task_id, success, message, files_deleted))
        
        # Start cleanup task
        self.folder_cleaner.schedule_cleanup(task_id, folder_path, interval_hours, cleanup_callback)
        
        # Add to treeview
        self.cleanup_tree.insert("", "end", iid=task_id, 
                               values=(folder_path, interval_hours, "Active", "Starting..."))
        
        # Save to database
        try:
            cursor = self.db.conn.cursor()
            cursor.execute("""INSERT INTO cleanup_tasks 
                             (user_id, folder_path, interval_hours) 
                             VALUES (?, ?, ?)""",
                          (self.app.current_user_id, folder_path, interval_hours))
            self.db.conn.commit()
        except Exception as e:
            logging.error(f"Failed to save cleanup task: {e}")
        
        messagebox.showinfo("Success", f"Cleanup task started for {folder_path}")
        
        # Disable start button temporarily
        self.start_btn.configure(state="disabled")
        self.after(2000, lambda: self.start_btn.configure(state="normal"))
    
    def update_cleanup_status(self, task_id, success, message, files_deleted):
        """Update cleanup task status in treeview"""
        try:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if self.cleanup_tree.exists(task_id):
                current_values = list(self.cleanup_tree.item(task_id)['values'])
                current_values[3] = current_time  # Update last run time
                self.cleanup_tree.item(task_id, values=current_values)
        except Exception as e:
            logging.error(f"Failed to update cleanup status: {e}")
    
    def stop_cleanup(self):
        selected = self.cleanup_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a cleanup task to stop")
            return
        
        task_id = selected[0]
        
        # Confirm stop
        if not messagebox.askyesno("Confirm Stop", "Are you sure you want to stop this cleanup task?"):
            return
        
        self.folder_cleaner.stop_cleanup(task_id)
        
        # Update treeview
        if self.cleanup_tree.exists(task_id):
            current_values = list(self.cleanup_tree.item(task_id)['values'])
            current_values[2] = "Stopped"  # Update status
            self.cleanup_tree.item(task_id, values=current_values)
        
        messagebox.showinfo("Success", "Cleanup task stopped")

class GmailCleanupApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Initialize fonts after tkinter root is created
        init_fonts()

        # Configure modern window
        self.title("TaskFlow AI - Intelligent Task Automation")
        self.geometry("1400x900")
        self.minsize(1200, 800)

        # Set window icon and configure appearance
        colors = theme_manager.get_colors()
        self.configure(fg_color=colors['background'])

        # Register for theme updates
        theme_manager.register_callback(self.on_theme_change)

        # Center window
        self.center_window()

        # Initialize variables
        self.current_user_id = None
        self.current_user_email = None
        self.session_manager = SessionManager()

        # Initialize frames
        self.login_frame = None
        self.dashboard_frame = None

        # Check for existing session
        self.check_session()

    def on_theme_change(self, theme):
        """Handle theme changes"""
        colors = theme_manager.get_colors()
        self.configure(fg_color=colors['background'])

        # Force update of all child widgets
        self.update_idletasks()
    
    def check_session(self):
        """Check for existing valid session"""
        session = self.session_manager.get_session()
        if session:
            self.current_user_id = session['user_id']
            self.current_user_email = session['email']
            self.show_dashboard()
        else:
            self.show_login()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
    
    def show_login(self):
        if self.dashboard_frame:
            self.dashboard_frame.destroy()
            self.dashboard_frame = None

        self.login_frame = LoginFrame(self, self)
        self.login_frame.pack(fill="both", expand=True)

        # Force update to ensure the frame is displayed
        self.update_idletasks()
    
    def show_dashboard(self):
        if self.login_frame:
            self.login_frame.destroy()
            self.login_frame = None

        self.dashboard_frame = DashboardFrame(self, self)
        self.dashboard_frame.pack(fill="both", expand=True)

        # Force update to ensure the frame is displayed
        self.update_idletasks()
    
    def logout(self):
        """Logout user and destroy session"""
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            self.current_user_id = None
            self.current_user_email = None
            
            # Destroy session
            self.session_manager.destroy_session()
            
            # Remove saved credentials
            if os.path.exists('config.json'):
                os.remove('config.json')
            
            self.show_login()
            messagebox.showinfo("Logged Out", "You have been logged out successfully")
    
    def on_closing(self):
        """Handle application closing"""
        if messagebox.askyesno("Exit", "Are you sure you want to exit?"):
            # Stop all cleanup tasks
            if hasattr(self, 'dashboard_frame') and self.dashboard_frame:
                self.dashboard_frame.folder_cleaner.running = False
            
            self.destroy()

def main():
    """Main application entry point"""
    try:
        # Create application
        app = GmailCleanupApp()
        
        # Set application icon (if available)
        try:
            app.iconbitmap("icon.ico")
        except:
            pass
        
        # Handle window closing
        app.protocol("WM_DELETE_WINDOW", app.on_closing)
        
        # Run application
        app.mainloop()
        
    except Exception as e:
        logging.error(f"Application error: {e}")
        messagebox.showerror("Application Error", f"An error occurred: {e}")

if __name__ == "__main__":
    main()
