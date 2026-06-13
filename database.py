"""
Database module for TaskFlow AI application.
Contains DatabaseManager class with all SQLite3 operations.
"""

import sqlite3
import threading
import hashlib
import time
import logging
from config import AppConfig

class DatabaseManager:
    """Manages all database operations for the application"""
    
    def __init__(self, db_name=None):
        """Initialize database connection and create tables"""
        self.db_name = db_name or AppConfig.DATABASE_NAME
        self.conn = sqlite3.connect(self.db_name, check_same_thread=False)
        self.lock = threading.Lock()
        self.create_tables()
    
    def create_tables(self):
        """Create all necessary database tables"""
        cursor = self.conn.cursor()
        
        # Users table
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
        
        # Cleanup tasks table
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
        
        # Email logs table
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
        
        # App settings table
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
        """Add a new user to the database"""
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
        """Verify user credentials and handle login attempts"""
        with self.lock:
            cursor = self.conn.cursor()
            hashed_password = hashlib.sha256(password.encode()).hexdigest()
            
            # Check failed login attempts
            cursor.execute("SELECT failed_login_attempts FROM users WHERE email = ?", (email,))
            result = cursor.fetchone()
            if result and result[0] >= AppConfig.MAX_FAILED_LOGIN_ATTEMPTS:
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
    
    def get_user_by_id(self, user_id):
        """Get user information by ID"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("SELECT id, email, is_active, last_login, created_at FROM users WHERE id = ?", 
                          (user_id,))
            return cursor.fetchone()
    
    def get_user_by_email(self, email):
        """Get user information by email"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("SELECT id, email, is_active, last_login, created_at FROM users WHERE email = ?", 
                          (email,))
            return cursor.fetchone()
    
    def update_user_status(self, user_id, is_active):
        """Update user active status"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("UPDATE users SET is_active = ? WHERE id = ?", (is_active, user_id))
            self.conn.commit()
            return cursor.rowcount > 0
    
    def reset_failed_login_attempts(self, email):
        """Reset failed login attempts for a user"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("UPDATE users SET failed_login_attempts = 0 WHERE email = ?", (email,))
            self.conn.commit()
            return cursor.rowcount > 0
    
    def save_setting(self, user_id, key, value):
        """Save or update a user setting"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""INSERT OR REPLACE INTO app_settings 
                             (user_id, setting_key, setting_value, updated_at) 
                             VALUES (?, ?, ?, CURRENT_TIMESTAMP)""", 
                          (user_id, key, value))
            self.conn.commit()
    
    def get_setting(self, user_id, key, default=None):
        """Get a user setting value"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("SELECT setting_value FROM app_settings WHERE user_id = ? AND setting_key = ?", 
                          (user_id, key))
            result = cursor.fetchone()
            return result[0] if result else default
    
    def get_all_settings(self, user_id):
        """Get all settings for a user"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("SELECT setting_key, setting_value FROM app_settings WHERE user_id = ?", 
                          (user_id,))
            return dict(cursor.fetchall())
    
    def delete_setting(self, user_id, key):
        """Delete a user setting"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM app_settings WHERE user_id = ? AND setting_key = ?",
                          (user_id, key))
            self.conn.commit()
            return cursor.rowcount > 0

    # Cleanup Tasks Methods
    def add_cleanup_task(self, user_id, folder_path, interval_hours):
        """Add a new cleanup task"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""INSERT INTO cleanup_tasks
                             (user_id, folder_path, interval_hours)
                             VALUES (?, ?, ?)""",
                          (user_id, folder_path, interval_hours))
            self.conn.commit()
            return cursor.lastrowid

    def get_cleanup_tasks(self, user_id):
        """Get all cleanup tasks for a user"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""SELECT id, folder_path, interval_hours, is_active,
                             last_cleanup, files_deleted, created_at
                             FROM cleanup_tasks WHERE user_id = ?""", (user_id,))
            return cursor.fetchall()

    def get_active_cleanup_tasks(self, user_id):
        """Get active cleanup tasks for a user"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""SELECT id, folder_path, interval_hours, last_cleanup,
                             files_deleted, created_at
                             FROM cleanup_tasks WHERE user_id = ? AND is_active = 1""", (user_id,))
            return cursor.fetchall()

    def update_cleanup_task(self, task_id, **kwargs):
        """Update cleanup task fields"""
        with self.lock:
            cursor = self.conn.cursor()

            # Build dynamic update query
            set_clauses = []
            values = []

            for field, value in kwargs.items():
                if field in ['folder_path', 'interval_hours', 'is_active', 'last_cleanup', 'files_deleted']:
                    set_clauses.append(f"{field} = ?")
                    values.append(value)

            if set_clauses:
                query = f"UPDATE cleanup_tasks SET {', '.join(set_clauses)} WHERE id = ?"
                values.append(task_id)
                cursor.execute(query, values)
                self.conn.commit()
                return cursor.rowcount > 0
            return False

    def delete_cleanup_task(self, task_id):
        """Delete a cleanup task"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM cleanup_tasks WHERE id = ?", (task_id,))
            self.conn.commit()
            return cursor.rowcount > 0

    def update_cleanup_stats(self, task_id, files_deleted):
        """Update cleanup task statistics"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""UPDATE cleanup_tasks
                             SET last_cleanup = CURRENT_TIMESTAMP, files_deleted = files_deleted + ?
                             WHERE id = ?""", (files_deleted, task_id))
            self.conn.commit()
            return cursor.rowcount > 0

    # Email Logs Methods
    def log_email(self, user_id, recipient, subject, status='sent'):
        """Log an email send attempt"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("INSERT INTO email_logs (user_id, recipient, subject, status) VALUES (?, ?, ?, ?)",
                         (user_id, recipient, subject, status))
            self.conn.commit()
            return cursor.lastrowid

    def get_email_logs(self, user_id, limit=100):
        """Get email logs for a user"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""SELECT id, recipient, subject, status, sent_at
                             FROM email_logs WHERE user_id = ?
                             ORDER BY sent_at DESC LIMIT ?""", (user_id, limit))
            return cursor.fetchall()

    def get_email_stats(self, user_id):
        """Get email statistics for a user"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""SELECT status, COUNT(*) as count
                             FROM email_logs WHERE user_id = ?
                             GROUP BY status""", (user_id,))
            return dict(cursor.fetchall())

    def delete_old_email_logs(self, days_old=30):
        """Delete email logs older than specified days"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("""DELETE FROM email_logs
                             WHERE sent_at < datetime('now', '-{} days')""".format(days_old))
            self.conn.commit()
            return cursor.rowcount

    # Database Maintenance Methods
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()

    def vacuum(self):
        """Optimize database"""
        with self.lock:
            self.conn.execute("VACUUM")

    def get_database_info(self):
        """Get database information"""
        with self.lock:
            cursor = self.conn.cursor()

            # Get table counts
            tables = ['users', 'cleanup_tasks', 'email_logs', 'app_settings']
            info = {}

            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                info[f"{table}_count"] = cursor.fetchone()[0]

            # Get database size
            cursor.execute("PRAGMA page_count")
            page_count = cursor.fetchone()[0]
            cursor.execute("PRAGMA page_size")
            page_size = cursor.fetchone()[0]
            info['database_size_bytes'] = page_count * page_size

            return info
