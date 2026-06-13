"""
Frontend module for TaskFlow AI application.
Contains all CustomTkinter UI components, themes, widgets, and event handlers.
"""

import os
import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import customtkinter as ctk

from config import (
    UIColors, ModernFonts, AppConfig, theme_manager, GMAIL_SETUP_GUIDE,
    init_fonts, HEADING_LARGE, HEADING_MEDIUM, HEADING_SMALL, 
    BODY_LARGE, BODY_MEDIUM, BODY_SMALL, BUTTON, CAPTION
)
from database import DatabaseManager
from backend import Validator, SessionManager, GeminiAI, EmailSender, FolderCleaner, AdvancedFolderCleaner, FileCleanupOptions

class ToastNotification(ctk.CTkToplevel):
    """Modern toast notification widget"""

    def __init__(self, parent, message, toast_type="info", duration=3000):
        super().__init__(parent)

        self.message = message
        self.toast_type = toast_type  # "success", "error", "info", "warning"
        self.duration = duration

        # Configure window
        self.withdraw()  # Hide initially
        self.overrideredirect(True)  # Remove window decorations
        self.attributes("-topmost", True)  # Always on top

        # Set colors based on type
        self.colors = self.get_toast_colors()

        self.setup_ui()
        self.position_toast()
        self.show_toast()

    def get_toast_colors(self):
        """Get colors based on toast type"""
        base_colors = theme_manager.get_colors()

        if self.toast_type == "success":
            return {
                'bg': "#10B981",  # Green
                'text': "#FFFFFF",
                'icon': "✓"
            }
        elif self.toast_type == "error":
            return {
                'bg': "#EF4444",  # Red
                'text': "#FFFFFF",
                'icon': "✗"
            }
        elif self.toast_type == "warning":
            return {
                'bg': "#F59E0B",  # Orange
                'text': "#FFFFFF",
                'icon': "⚠"
            }
        else:  # info
            return {
                'bg': base_colors['primary'],
                'text': "#FFFFFF",
                'icon': "ℹ"
            }

    def setup_ui(self):
        """Setup toast UI"""
        # Main container
        self.main_frame = ctk.CTkFrame(
            self,
            fg_color=self.colors['bg'],
            corner_radius=12,
            border_width=0
        )
        self.main_frame.pack(fill="both", expand=True, padx=2, pady=2)

        # Content frame
        content_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=12)

        # Icon
        icon_label = ctk.CTkLabel(
            content_frame,
            text=self.colors['icon'],
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self.colors['text']
        )
        icon_label.pack(side="left", padx=(0, 12))

        # Message
        message_label = ctk.CTkLabel(
            content_frame,
            text=self.message,
            font=BODY_MEDIUM,
            text_color=self.colors['text'],
            wraplength=300
        )
        message_label.pack(side="left", fill="x", expand=True)

        # Close button
        close_btn = ctk.CTkButton(
            content_frame,
            text="×",
            width=20,
            height=20,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="transparent",
            text_color=self.colors['text'],
            hover_color=self.colors['bg'],
            command=self.hide_toast
        )
        close_btn.pack(side="right", padx=(12, 0))

    def position_toast(self):
        """Position toast at top-right of parent window"""
        self.update_idletasks()

        # Get parent window position and size
        parent = self.master
        parent.update_idletasks()

        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_width = parent.winfo_width()

        # Calculate toast position
        toast_width = 350
        toast_height = 60

        x = parent_x + parent_width - toast_width - 20
        y = parent_y + 20

        self.geometry(f"{toast_width}x{toast_height}+{x}+{y}")

    def show_toast(self):
        """Show toast with animation"""
        self.deiconify()

        # Fade in animation
        self.attributes("-alpha", 0.0)
        self.fade_in()

        # Auto-hide after duration
        if self.duration > 0:
            self.after(self.duration, self.hide_toast)

    def fade_in(self, alpha=0.0):
        """Fade in animation"""
        alpha += 0.1
        if alpha <= 1.0:
            self.attributes("-alpha", alpha)
            self.after(50, lambda: self.fade_in(alpha))
        else:
            self.attributes("-alpha", 1.0)

    def fade_out(self, alpha=1.0):
        """Fade out animation"""
        alpha -= 0.1
        if alpha >= 0.0:
            self.attributes("-alpha", alpha)
            self.after(50, lambda: self.fade_out(alpha))
        else:
            self.destroy()

    def hide_toast(self):
        """Hide toast with animation"""
        self.fade_out()

def show_toast(parent, message, toast_type="info", duration=3000):
    """Convenience function to show toast notification"""
    return ToastNotification(parent, message, toast_type, duration)

class LoginFrame(ctk.CTkFrame):
    """Modern login interface"""
    
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.db = DatabaseManager()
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
        """Setup the modern login UI"""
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

        app_title = ctk.CTkLabel(title_stack, text=AppConfig.APP_NAME,
                                font=HEADING_LARGE,
                                text_color=self.colors['text_primary'])
        app_title.pack(anchor="w")

        subtitle = ctk.CTkLabel(title_stack, text=AppConfig.APP_SUBTITLE,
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
        
        self.setup_right_side_content()
        
        # Load saved credentials
        self.load_credentials()

    def setup_right_side_content(self):
        """Setup the right side branding content"""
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
        """Load saved credentials"""
        try:
            if os.path.exists(AppConfig.CONFIG_FILE):
                with open(AppConfig.CONFIG_FILE, 'r') as f:
                    config = json.load(f)
                    if config.get('remember'):
                        self.email_entry.insert(0, config.get('email', ''))
                        self.password_entry.insert(0, config.get('password', ''))
                        self.remember_var.set(True)
                        self.validate_form()
        except:
            pass

    def save_credentials(self):
        """Save credentials if remember me is checked"""
        if self.remember_var.get():
            config = {
                'email': self.email_entry.get(),
                'password': self.password_entry.get(),
                'remember': True
            }
            with open(AppConfig.CONFIG_FILE, 'w') as f:
                json.dump(config, f)
        else:
            if os.path.exists(AppConfig.CONFIG_FILE):
                os.remove(AppConfig.CONFIG_FILE)

    def login(self):
        """Handle user login"""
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
            show_toast(self.app, "Login successful!", "success")
        else:
            self.validation_label.configure(text=message)
            show_toast(self.app, message, "error")
            self.login_btn.configure(text="Sign In", state="normal")

    def show_signup(self):
        """Show signup window"""
        signup_window = SignupWindow(self, self.db)

    def forgot_password(self):
        """Handle forgot password"""
        show_toast(self.app, "Please contact your administrator to reset your password. For security reasons, password reset functionality is not implemented in this demo.", "info", 5000)

class SignupWindow(ctk.CTkToplevel):
    """Signup window for new user registration"""

    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.title("Sign Up")
        self.geometry("450x550")
        self.resizable(False, False)

        # Center the window
        self.transient(parent)
        self.grab_set()

        self.setup_ui()

    def setup_ui(self):
        """Setup signup UI with simplified layout"""
        # Use a simple single frame layout
        main_frame = ctk.CTkFrame(self, fg_color="#ffffff", corner_radius=0)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        title = ctk.CTkLabel(main_frame, text="Sign Up",
                            font=ctk.CTkFont(size=24, weight="bold"),
                            text_color="#2c3e50")
        title.pack(pady=(10, 20))

        # Email field
        email_label = ctk.CTkLabel(main_frame, text="Email Address",
                                  font=ctk.CTkFont(size=14, weight="bold"))
        email_label.pack(anchor="w", padx=20, pady=(0, 5))

        self.email_entry = ctk.CTkEntry(main_frame,
                                       placeholder_text="Enter your email",
                                       height=40)
        self.email_entry.pack(fill="x", padx=20, pady=(0, 10))
        self.email_entry.bind("<KeyRelease>", self.validate_form)

        # Password field
        password_label = ctk.CTkLabel(main_frame, text="Password",
                                     font=ctk.CTkFont(size=14, weight="bold"))
        password_label.pack(anchor="w", padx=20, pady=(0, 5))

        self.password_entry = ctk.CTkEntry(main_frame,
                                          placeholder_text="Enter your password",
                                          show="*",
                                          height=40)
        self.password_entry.pack(fill="x", padx=20, pady=(0, 10))
        self.password_entry.bind("<KeyRelease>", self.validate_form)

        # Confirm password field
        confirm_label = ctk.CTkLabel(main_frame, text="Confirm Password",
                                    font=ctk.CTkFont(size=14, weight="bold"))
        confirm_label.pack(anchor="w", padx=20, pady=(0, 5))

        self.confirm_entry = ctk.CTkEntry(main_frame,
                                         placeholder_text="Confirm your password",
                                         show="*",
                                         height=40)
        self.confirm_entry.pack(fill="x", padx=20, pady=(0, 10))
        self.confirm_entry.bind("<KeyRelease>", self.validate_form)
        self.confirm_entry.bind("<Return>", lambda e: self.signup())

        # Compact password requirements
        requirements_frame = ctk.CTkFrame(main_frame, fg_color="#f8f9fa", corner_radius=5)
        requirements_frame.pack(fill="x", padx=20, pady=(0, 10))

        req_title = ctk.CTkLabel(requirements_frame, text="Password: 8-10 chars, uppercase, lowercase, number",
                                font=ctk.CTkFont(size=10),
                                text_color="#7f8c8d")
        req_title.pack(padx=10, pady=5)

        # Validation message
        self.validation_label = ctk.CTkLabel(main_frame, text="",
                                           font=ctk.CTkFont(size=12),
                                           text_color="#e74c3c")
        self.validation_label.pack(pady=(0, 10))

        # Signup button
        self.signup_btn = ctk.CTkButton(main_frame, text="Sign Up",
                                       height=40,
                                       font=ctk.CTkFont(size=16, weight="bold"),
                                       command=self.signup,
                                       state="disabled")
        self.signup_btn.pack(fill="x", padx=20, pady=(10, 10))

        # Cancel button
        cancel_btn = ctk.CTkButton(main_frame, text="Cancel",
                                  fg_color="#95a5a6",
                                  hover_color="#7f8c8d",
                                  height=40,
                                  command=self.destroy)
        cancel_btn.pack(fill="x", padx=20, pady=(0, 10))

    def validate_form(self, event=None):
        """Real-time form validation for signup"""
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
                show_toast(self, message, "error", 4000)
                self.signup_btn.configure(state="disabled")
                return

        # Confirm password validation
        if password and confirm and password != confirm:
            self.validation_label.configure(text="Passwords do not match")
            # Show popup message for password mismatch
            show_toast(self, "Passwords do not match. Please ensure both password fields are identical.", "error", 4000)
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
        """Handle user signup"""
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
            show_toast(self, message, "error", 4000)
            return

        if password != confirm:
            self.validation_label.configure(text="Passwords do not match")
            # Show popup message for password mismatch
            show_toast(self, "Passwords do not match. Please ensure both password fields are identical.", "error", 4000)
            return

        # Disable signup button during registration
        self.signup_btn.configure(text="Signing Up...", state="disabled")
        self.update()

        # Create user
        user_id = self.db.add_user(email, password)

        if user_id:
            show_toast(self.master, "Account created successfully! You can now sign in.", "success")
            self.destroy()
        else:
            self.validation_label.configure(text="Email already exists")
            show_toast(self, "Email already exists. Please use a different email address.", "error")
            self.signup_btn.configure(text="Sign Up", state="normal")

class SettingsWindow(ctk.CTkToplevel):
    """Settings configuration window"""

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
        """Setup settings UI"""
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
        """Load current settings"""
        db = DatabaseManager()

        # Load API key
        api_key = db.get_setting(self.app.current_user_id, 'gemini_api_key', '')
        if api_key:
            self.api_key_entry.insert(0, api_key)

        # Load default Gmail
        default_gmail = db.get_setting(self.app.current_user_id, 'default_gmail', '')
        if default_gmail:
            self.default_gmail.insert(0, default_gmail)

    def save_settings(self):
        """Save settings"""
        db = DatabaseManager()

        api_key = self.api_key_entry.get()
        default_gmail = self.default_gmail.get()

        # Validate Gmail if provided
        if default_gmail and not Validator.validate_email(default_gmail):
            show_toast(self, "Invalid Gmail address format", "error")
            return

        # Save settings
        db.save_setting(self.app.current_user_id, 'gemini_api_key', api_key)
        db.save_setting(self.app.current_user_id, 'default_gmail', default_gmail)

        show_toast(self.master, "Settings saved successfully!", "success")
        self.destroy()

    def test_api_key(self):
        """Test API key"""
        api_key = self.api_key_entry.get()
        if not api_key:
            show_toast(self, "Please enter an API key first", "error")
            return

        # Test API key
        gemini = GeminiAI(api_key)
        success, message = gemini.test_api_key()

        if success:
            show_toast(self, "API key is valid and working!", "success")
        else:
            show_toast(self, f"API key test failed: {message}", "error")

    def toggle_api_key_visibility(self):
        """Toggle API key visibility"""
        current_show = self.api_key_entry.cget("show")
        if current_show == "*":
            self.api_key_entry.configure(show="")
        else:
            self.api_key_entry.configure(show="*")

# Import dashboard components from separate file
try:
    from dashboard_components import DashboardFrame, CleanupOptionsDialog
except ImportError:
    # Fallback basic dashboard frame if dashboard_components doesn't exist
    class DashboardFrame(ctk.CTkFrame):
        """Basic dashboard frame - full implementation in dashboard_components.py"""

        def __init__(self, parent, app):
            super().__init__(parent, fg_color="transparent")
            self.app = app
            self.db = DatabaseManager()
            self.colors = theme_manager.get_colors()

            # Initialize services
            api_key = self.db.get_setting(app.current_user_id, 'gemini_api_key', '')
            self.gemini_ai = GeminiAI(api_key)
            self.email_sender = EmailSender()
            self.folder_cleaner = FolderCleaner()

            self.setup_basic_ui()

        def setup_basic_ui(self):
            """Setup basic dashboard UI"""
            # Main container
            container = ctk.CTkFrame(self, fg_color="transparent")
            container.pack(fill="both", expand=True, padx=20, pady=20)

            # Title
            title = ctk.CTkLabel(container, text="TaskFlow AI Dashboard",
                                font=HEADING_LARGE,
                                text_color=self.colors['text_primary'])
            title.pack(pady=(0, 20))

            # Quick actions
            actions_frame = ctk.CTkFrame(container, fg_color=self.colors['card'])
            actions_frame.pack(fill="x", pady=(0, 20))

            actions_title = ctk.CTkLabel(actions_frame, text="Quick Actions",
                                        font=HEADING_MEDIUM,
                                        text_color=self.colors['text_primary'])
            actions_title.pack(pady=20)

            # Action buttons
            btn_frame = ctk.CTkFrame(actions_frame, fg_color="transparent")
            btn_frame.pack(pady=(0, 20))

            email_btn = ctk.CTkButton(btn_frame, text="📧 Email Automation",
                                     width=200, height=50,
                                     command=self.open_email_automation)
            email_btn.pack(side="left", padx=10)

            cleanup_btn = ctk.CTkButton(btn_frame, text="🗂️ Folder Cleanup",
                                       width=200, height=50,
                                       command=self.open_folder_cleanup)
            cleanup_btn.pack(side="left", padx=10)

            settings_btn = ctk.CTkButton(btn_frame, text="⚙️ Settings",
                                        width=200, height=50,
                                        command=self.open_settings)
            settings_btn.pack(side="left", padx=10)

        def open_email_automation(self):
            """Open email automation window"""
            show_toast(self.app, "Email automation feature - full implementation in dashboard_components.py", "info")

        def open_folder_cleanup(self):
            """Open folder cleanup window"""
            show_toast(self.app, "Folder cleanup feature - full implementation in dashboard_components.py", "info")

        def open_settings(self):
            """Open settings window"""
            SettingsWindow(self, self.app)

    class CleanupOptionsDialog(ctk.CTkToplevel):
        """Basic cleanup options dialog"""

        def __init__(self, parent, folder_path):
            super().__init__(parent)
            self.folder_path = folder_path
            self.result = None

            self.title("Cleanup Options")
            self.geometry("400x300")

            # Basic UI
            label = ctk.CTkLabel(self, text=f"Cleanup options for: {folder_path}")
            label.pack(pady=20)

            # Simple cleanup button
            cleanup_btn = ctk.CTkButton(self, text="Start Basic Cleanup",
                                       command=self.start_cleanup)
            cleanup_btn.pack(pady=10)

            cancel_btn = ctk.CTkButton(self, text="Cancel",
                                      command=self.destroy)
            cancel_btn.pack(pady=10)

        def start_cleanup(self):
            """Start basic cleanup"""
            self.result = {
                'delete_old_files': True,
                'days_old': 7,
                'delete_temp_files': True,
                'delete_log_files': False,
                'delete_large_files': False,
                'large_file_size': 100,
                'delete_empty_folders': True
            }
            self.destroy()
