"""
Backend module for TaskFlow AI application.
Contains business logic, validation, email handling, AI integration, and utilities.
"""

import os
import re
import json
import time
import hashlib
import smtplib
import threading
import schedule
import requests
import shutil
import logging
from pathlib import Path
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import google.generativeai as genai

from config import AppConfig, APIKeys

# Configure logging
logging.basicConfig(level=getattr(logging, AppConfig.LOG_LEVEL), 
                   format=AppConfig.LOG_FORMAT)

class Validator:
    """Validation utilities for various input types"""
    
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
            server = smtplib.SMTP(AppConfig.SMTP_SERVER, AppConfig.SMTP_PORT)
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
            if interval > AppConfig.MAX_CLEANUP_INTERVAL_HOURS:
                return False, f"Interval cannot exceed {AppConfig.MAX_CLEANUP_INTERVAL_HOURS // 24} days"
            return True, "Interval is valid"
        except ValueError:
            return False, "Please enter a valid number for interval"

class SessionManager:
    """Manages user sessions and authentication state"""
    
    def __init__(self):
        self.session_file = AppConfig.SESSION_FILE
        self.session_timeout = AppConfig.SESSION_TIMEOUT
    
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
    
    def update_activity(self):
        """Update last activity timestamp"""
        session = self.get_session()
        if session:
            session['last_activity'] = time.time()
            with open(self.session_file, 'w') as f:
                json.dump(session, f)

class GeminiAI:
    """Handles Gemini AI integration for email generation"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or APIKeys.get_gemini_api_key()
        self.api_url = AppConfig.GEMINI_API_URL
        if self.api_key:
            genai.configure(api_key=self.api_key)
    
    def set_api_key(self, api_key):
        """Set API key"""
        self.api_key = api_key
        if api_key:
            genai.configure(api_key=api_key)
    
    def test_api_key(self):
        """Test if API key is valid"""
        if not self.api_key:
            return False, "API key not provided"
        
        try:
            response = self.generate_email("Test prompt", test_mode=True)
            if "Error" not in response:
                return True, "API key is valid"
            else:
                return False, "Invalid API key or quota exceeded"
        except:
            return False, "Failed to connect to Gemini API"
    
    def generate_email(self, prompt, test_mode=False):
        """Generate email content using Gemini AI"""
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
    """Handles email sending functionality"""
    
    def __init__(self):
        self.smtp_server = AppConfig.SMTP_SERVER
        self.smtp_port = AppConfig.SMTP_PORT
    
    def send_email(self, sender_email, app_password, recipient, subject, body):
        """Send a single email"""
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
        """Send bulk emails with progress tracking"""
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
    """Handles automated folder cleanup functionality"""

    def __init__(self):
        self.active_tasks = {}
        self.running = True

    def clean_folder(self, folder_path, hours_old=24):
        """Clean files in a folder based on age"""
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
        """Schedule recurring cleanup task"""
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
        """Stop a specific cleanup task"""
        if task_id in self.active_tasks:
            del self.active_tasks[task_id]
            logging.info(f"Stopped cleanup task {task_id}")

    def get_active_tasks(self):
        """Get list of active cleanup tasks"""
        return list(self.active_tasks.keys())

    def stop_all_tasks(self):
        """Stop all cleanup tasks"""
        self.running = False
        self.active_tasks.clear()
        logging.info("Stopped all cleanup tasks")

class FileCleanupOptions:
    """Represents cleanup options for advanced file cleaning"""

    def __init__(self, delete_old_files=True, days_old=7, delete_temp_files=True,
                 delete_log_files=False, delete_large_files=False, large_file_size=100,
                 delete_empty_folders=True):
        self.delete_old_files = delete_old_files
        self.days_old = days_old
        self.delete_temp_files = delete_temp_files
        self.delete_log_files = delete_log_files
        self.delete_large_files = delete_large_files
        self.large_file_size = large_file_size  # in MB
        self.delete_empty_folders = delete_empty_folders

class AdvancedFolderCleaner:
    """Advanced folder cleaner with detailed options"""

    @staticmethod
    def perform_cleanup(path, options):
        """Perform cleanup based on detailed options"""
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
                if options.delete_old_files and item['age_days'] > options.days_old:
                    should_delete = True

                # Check file type filters
                if item['is_file']:
                    file_ext = os.path.splitext(item['name'])[1].lower()

                    if options.delete_temp_files and file_ext in ['.tmp', '.temp', '.cache']:
                        should_delete = True

                    if options.delete_log_files and file_ext in ['.log', '.txt'] and 'log' in item['name'].lower():
                        should_delete = True

                    if options.delete_large_files and item['size'] > options.large_file_size * 1024 * 1024:
                        should_delete = True

                # Check empty folders
                elif options.delete_empty_folders:
                    try:
                        if not os.listdir(item['path']):  # Empty folder
                            should_delete = True
                    except:
                        pass

                if should_delete:
                    items_to_delete.append(item)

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

            return {
                'success': True,
                'files_deleted': files_deleted,
                'folders_deleted': folders_deleted,
                'total_size_freed': total_size_freed,
                'errors': errors,
                'items_to_delete': len(items_to_delete)
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'files_deleted': 0,
                'folders_deleted': 0,
                'total_size_freed': 0,
                'errors': [str(e)]
            }
