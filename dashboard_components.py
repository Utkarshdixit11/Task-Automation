"""
Dashboard components for TaskFlow AI application.
Contains the main dashboard interface and related components.
"""

import os
import threading
import time
from datetime import datetime
from tkinter import messagebox, filedialog
import customtkinter as ctk

from config import (
    theme_manager, AppConfig,
    HEADING_LARGE, HEADING_MEDIUM, HEADING_SMALL, 
    BODY_LARGE, BODY_MEDIUM, BODY_SMALL, BUTTON, CAPTION
)
from database import DatabaseManager
from backend import Validator, GeminiAI, EmailSender, FolderCleaner, AdvancedFolderCleaner, FileCleanupOptions

# Import toast notification function
def show_toast(parent, message, toast_type="info", duration=3000):
    """Import toast function from frontend module"""
    try:
        from frontend import show_toast as _show_toast
        return _show_toast(parent, message, toast_type, duration)
    except ImportError:
        # Fallback to messagebox if toast is not available
        if toast_type == "error":
            messagebox.showerror("Error", message)
        elif toast_type == "success":
            messagebox.showinfo("Success", message)
        else:
            messagebox.showinfo("Info", message)

class DashboardFrame(ctk.CTkFrame):
    """Main dashboard interface with modern design"""
    
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.db = DatabaseManager()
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

        # Update navigation buttons
        if hasattr(self, 'nav_buttons'):
            for view_id, btn in self.nav_buttons.items():
                if view_id == self.current_view:
                    btn.configure(fg_color=self.colors['primary'], text_color="white")
                else:
                    btn.configure(fg_color="transparent", text_color=self.colors['text_secondary'])

    def load_user_settings(self):
        """Load user-specific settings"""
        default_gmail = self.db.get_setting(self.app.current_user_id, 'default_gmail', '')
        # Settings will be applied when email forms are created

    def setup_ui(self):
        """Setup the main dashboard UI"""
        # Main container
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

        # Modern sidebar navigation
        self.sidebar = ctk.CTkFrame(self.container,
                                   width=AppConfig.SIDEBAR_WIDTH,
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
        """Setup the modern sidebar navigation"""
        # Sidebar header
        header_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        header_frame.pack(fill="x", padx=24, pady=(32, 40))

        # App branding
        brand_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        brand_frame.pack(fill="x")

        app_icon = ctk.CTkLabel(brand_frame, text="🚀",
                               font=ctk.CTkFont(size=24))
        app_icon.pack(side="left", padx=(0, 12))

        app_name = ctk.CTkLabel(brand_frame, text=AppConfig.APP_NAME,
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

    def setup_dashboard_view(self):
        """Setup the modern dashboard overview"""
        # Welcome message
        welcome_frame = ctk.CTkFrame(self.content_frame, fg_color=self.colors['card'], corner_radius=16)
        welcome_frame.pack(fill="x", pady=(0, 24))
        
        welcome_content = ctk.CTkFrame(welcome_frame, fg_color="transparent")
        welcome_content.pack(fill="x", padx=24, pady=24)
        
        welcome_title = ctk.CTkLabel(welcome_content, 
                                    text=f"Welcome back, {self.app.current_user_email.split('@')[0].title()}!",
                                    font=HEADING_MEDIUM,
                                    text_color=self.colors['text_primary'])
        welcome_title.pack(anchor="w", pady=(0, 8))
        
        welcome_desc = ctk.CTkLabel(welcome_content,
                                   text="Your intelligent task automation dashboard is ready. Choose an action below to get started.",
                                   font=BODY_MEDIUM,
                                   text_color=self.colors['text_secondary'])
        welcome_desc.pack(anchor="w")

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
        """Setup single email tab content"""
        single_tab = self.email_tabview.tab("Single Email")

        # Main container with padding
        main_container = ctk.CTkFrame(single_tab, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=24, pady=24)

        # Two-column layout
        columns_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        columns_frame.pack(fill="both", expand=True)

        # Left column - Email form
        left_column = ctk.CTkFrame(columns_frame, fg_color=self.colors['card'], corner_radius=16)
        left_column.pack(side="left", fill="both", expand=True, padx=(0, 12))

        # Right column - AI Assistant
        right_column = ctk.CTkFrame(columns_frame, fg_color=self.colors['card'], corner_radius=16)
        right_column.pack(side="right", fill="both", expand=True, padx=(12, 0))

        # Setup left column content
        self.setup_email_form(left_column)

        # Setup right column content
        self.setup_ai_assistant(right_column)

    def setup_email_form(self, parent):
        """Setup the email form"""
        form_content = ctk.CTkFrame(parent, fg_color="transparent")
        form_content.pack(fill="both", expand=True, padx=24, pady=24)

        # Form title
        form_title = ctk.CTkLabel(form_content, text="📧 Compose Email",
                                 font=HEADING_SMALL,
                                 text_color=self.colors['text_primary'])
        form_title.pack(anchor="w", pady=(0, 20))

        # Gmail credentials section
        creds_frame = ctk.CTkFrame(form_content, fg_color=self.colors['surface'], corner_radius=12)
        creds_frame.pack(fill="x", pady=(0, 16))

        creds_content = ctk.CTkFrame(creds_frame, fg_color="transparent")
        creds_content.pack(fill="x", padx=16, pady=16)

        creds_title = ctk.CTkLabel(creds_content, text="Gmail Credentials",
                                  font=BODY_MEDIUM,
                                  text_color=self.colors['text_primary'])
        creds_title.pack(anchor="w", pady=(0, 12))

        # Gmail email
        gmail_label = ctk.CTkLabel(creds_content, text="Gmail Email:",
                                  font=BODY_SMALL,
                                  text_color=self.colors['text_secondary'])
        gmail_label.pack(anchor="w", pady=(0, 4))

        self.gmail_email = ctk.CTkEntry(creds_content,
                                       placeholder_text="your.email@gmail.com",
                                       height=40,
                                       corner_radius=8,
                                       border_width=1,
                                       border_color=self.colors['input_border'],
                                       fg_color=self.colors['input_bg'],
                                       text_color=self.colors['text_input'],
                                       font=BODY_MEDIUM)
        self.gmail_email.pack(fill="x", pady=(0, 12))

        # Load default Gmail if set
        default_gmail = self.db.get_setting(self.app.current_user_id, 'default_gmail', '')
        if default_gmail:
            self.gmail_email.insert(0, default_gmail)

        # App password
        password_label = ctk.CTkLabel(creds_content, text="App Password:",
                                     font=BODY_SMALL,
                                     text_color=self.colors['text_secondary'])
        password_label.pack(anchor="w", pady=(0, 4))

        self.app_password = ctk.CTkEntry(creds_content,
                                        placeholder_text="16-character app password",
                                        show="*",
                                        height=40,
                                        corner_radius=8,
                                        border_width=1,
                                        border_color=self.colors['input_border'],
                                        fg_color=self.colors['input_bg'],
                                        text_color=self.colors['text_input'],
                                        font=BODY_MEDIUM)
        self.app_password.pack(fill="x", pady=(0, 8))

        # Test connection button
        test_btn = ctk.CTkButton(creds_content, text="Test Connection",
                                height=32,
                                corner_radius=8,
                                fg_color=self.colors['secondary'],
                                text_color=self.colors['text_primary'],
                                hover_color=self.colors['border'],
                                font=BODY_SMALL,
                                command=self.test_gmail_connection)
        test_btn.pack(anchor="w")

        # Email details section
        details_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        details_frame.pack(fill="x", pady=(0, 16))

        # Recipient
        recipient_label = ctk.CTkLabel(details_frame, text="To:",
                                      font=BODY_SMALL,
                                      text_color=self.colors['text_secondary'])
        recipient_label.pack(anchor="w", pady=(0, 4))

        self.recipient = ctk.CTkEntry(details_frame,
                                     placeholder_text="recipient@example.com",
                                     height=40,
                                     corner_radius=8,
                                     border_width=1,
                                     border_color=self.colors['input_border'],
                                     fg_color=self.colors['input_bg'],
                                     text_color=self.colors['text_input'],
                                     font=BODY_MEDIUM)
        self.recipient.pack(fill="x", pady=(0, 12))

        # Subject
        subject_label = ctk.CTkLabel(details_frame, text="Subject:",
                                    font=BODY_SMALL,
                                    text_color=self.colors['text_secondary'])
        subject_label.pack(anchor="w", pady=(0, 4))

        self.subject = ctk.CTkEntry(details_frame,
                                   placeholder_text="Email subject",
                                   height=40,
                                   corner_radius=8,
                                   border_width=1,
                                   border_color=self.colors['input_border'],
                                   fg_color=self.colors['input_bg'],
                                   text_color=self.colors['text_input'],
                                   font=BODY_MEDIUM)
        self.subject.pack(fill="x", pady=(0, 12))

        # Email body
        body_label = ctk.CTkLabel(details_frame, text="Message:",
                                 font=BODY_SMALL,
                                 text_color=self.colors['text_secondary'])
        body_label.pack(anchor="w", pady=(0, 4))

        self.email_body = ctk.CTkTextbox(details_frame,
                                        height=200,
                                        corner_radius=8,
                                        border_width=1,
                                        border_color=self.colors['input_border'],
                                        fg_color=self.colors['input_bg'],
                                        text_color=self.colors['text_input'],
                                        font=BODY_MEDIUM)
        self.email_body.pack(fill="x", pady=(0, 20))

        # Send button
        self.send_btn = ctk.CTkButton(details_frame, text="📧 Send Email",
                                     height=44,
                                     corner_radius=12,
                                     fg_color=self.colors['primary'],
                                     hover_color=self.colors['primary_hover'],
                                     font=BUTTON,
                                     command=self.send_single_email)
        self.send_btn.pack(fill="x")

    def setup_ai_assistant(self, parent):
        """Setup the AI assistant panel"""
        ai_content = ctk.CTkFrame(parent, fg_color="transparent")
        ai_content.pack(fill="both", expand=True, padx=24, pady=24)

        # AI title
        ai_title = ctk.CTkLabel(ai_content, text="🤖 AI Email Assistant",
                               font=HEADING_SMALL,
                               text_color=self.colors['text_primary'])
        ai_title.pack(anchor="w", pady=(0, 20))

        # AI description
        ai_desc = ctk.CTkLabel(ai_content,
                              text="Describe what you want to write and let AI generate a professional email for you.",
                              font=BODY_SMALL,
                              text_color=self.colors['text_secondary'],
                              wraplength=300)
        ai_desc.pack(anchor="w", pady=(0, 16))

        # Prompt input
        prompt_label = ctk.CTkLabel(ai_content, text="Email Prompt:",
                                   font=BODY_SMALL,
                                   text_color=self.colors['text_secondary'])
        prompt_label.pack(anchor="w", pady=(0, 4))

        self.prompt_entry = ctk.CTkTextbox(ai_content,
                                          height=120,
                                          corner_radius=8,
                                          border_width=1,
                                          border_color=self.colors['input_border'],
                                          fg_color=self.colors['input_bg'],
                                          text_color=self.colors['text_input'],
                                          font=BODY_MEDIUM)
        self.prompt_entry.pack(fill="x", pady=(0, 16))

        # Example prompts
        examples_frame = ctk.CTkFrame(ai_content, fg_color=self.colors['surface'], corner_radius=8)
        examples_frame.pack(fill="x", pady=(0, 16))

        examples_content = ctk.CTkFrame(examples_frame, fg_color="transparent")
        examples_content.pack(fill="x", padx=12, pady=12)

        examples_title = ctk.CTkLabel(examples_content, text="💡 Example Prompts:",
                                     font=BODY_SMALL,
                                     text_color=self.colors['text_primary'])
        examples_title.pack(anchor="w", pady=(0, 8))

        examples = [
            "Write a follow-up email for a job interview",
            "Request a meeting with a client",
            "Thank you email for a business partnership",
            "Apology email for a delayed delivery"
        ]

        for example in examples:
            example_btn = ctk.CTkButton(examples_content, text=f"• {example}",
                                       height=28,
                                       corner_radius=6,
                                       fg_color="transparent",
                                       text_color=self.colors['text_secondary'],
                                       hover_color=self.colors['border'],
                                       font=BODY_SMALL,
                                       anchor="w",
                                       command=lambda e=example: self.use_example_prompt(e))
            example_btn.pack(fill="x", pady=2)

        # Generate button
        generate_btn = ctk.CTkButton(ai_content, text="✨ Generate Email",
                                    height=44,
                                    corner_radius=12,
                                    fg_color=self.colors['accent'],
                                    hover_color="#7c3aed",
                                    font=BUTTON,
                                    command=self.generate_email)
        generate_btn.pack(fill="x", pady=(0, 16))

        # API status
        api_status = self.check_api_status()
        status_color = self.colors['success'] if api_status else self.colors['error']
        status_text = "✅ AI Ready" if api_status else "❌ API Key Required"

        status_label = ctk.CTkLabel(ai_content, text=status_text,
                                   font=BODY_SMALL,
                                   text_color=status_color)
        status_label.pack(anchor="w")

    def check_api_status(self):
        """Check if Gemini API key is configured"""
        api_key = self.db.get_setting(self.app.current_user_id, 'gemini_api_key', '')
        return bool(api_key)

    def refresh_api_key(self):
        """Refresh the API key from database"""
        api_key = self.db.get_setting(self.app.current_user_id, 'gemini_api_key', '')
        self.gemini_ai.set_api_key(api_key)
        return bool(api_key)

    def use_example_prompt(self, example):
        """Use an example prompt"""
        self.prompt_entry.delete("1.0", "end")
        self.prompt_entry.insert("1.0", example)

    def test_gmail_connection(self):
        """Test Gmail connection"""
        gmail_email = self.gmail_email.get().strip()
        app_password = self.app_password.get()

        if not gmail_email or not app_password:
            show_toast(self, "Please enter both Gmail email and app password", "error")
            return

        if not Validator.validate_email(gmail_email):
            show_toast(self, "Invalid Gmail email format", "error")
            return

        # Test connection
        success, message = Validator.validate_gmail_credentials(gmail_email, app_password)

        if success:
            show_toast(self, "Gmail connection successful! ✅", "success")
        else:
            show_toast(self, f"Gmail connection failed: {message}", "error")

    def generate_email(self):
        """Generate email content using AI"""
        prompt = self.prompt_entry.get("1.0", "end-1c").strip()
        if not prompt:
            show_toast(self, "Please enter a prompt for email generation", "error")
            return

        # Refresh API key from database
        if not self.refresh_api_key():
            show_toast(self, "Gemini API key not configured. Please set it in Settings.", "error")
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
            show_toast(self, "Please fill in all fields", "error")
            return

        if not Validator.validate_email(gmail_email):
            show_toast(self, "Invalid Gmail email format", "error")
            return

        if not Validator.validate_email(recipient):
            show_toast(self, "Invalid recipient email format", "error")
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
            show_toast(self, message, "success")
            # Log email
            self.db.log_email(self.app.current_user_id, recipient, subject, "sent")
            # Clear form optionally
            if messagebox.askyesno("Clear Form", "Email sent successfully! Clear the form for next email?"):
                self.recipient.delete(0, "end")
                self.subject.delete(0, "end")
                self.email_body.delete("1.0", "end")
                self.prompt_entry.delete("1.0", "end")
        else:
            show_toast(self, message, "error")
            # Log failed email
            self.db.log_email(self.app.current_user_id, recipient, subject, "failed")

    def setup_bulk_email_content(self):
        """Setup bulk email tab content"""
        bulk_tab = self.email_tabview.tab("Bulk Email")

        # Main container with padding
        main_container = ctk.CTkFrame(bulk_tab, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=24, pady=24)

        # Form container
        form_container = ctk.CTkFrame(main_container, fg_color=self.colors['card'], corner_radius=16)
        form_container.pack(fill="both", expand=True)

        form_content = ctk.CTkFrame(form_container, fg_color="transparent")
        form_content.pack(fill="both", expand=True, padx=24, pady=24)

        # Form title
        form_title = ctk.CTkLabel(form_content, text="📧 Bulk Email Sender",
                                 font=HEADING_SMALL,
                                 text_color=self.colors['text_primary'])
        form_title.pack(anchor="w", pady=(0, 20))

        # Gmail credentials section
        creds_frame = ctk.CTkFrame(form_content, fg_color=self.colors['surface'], corner_radius=12)
        creds_frame.pack(fill="x", pady=(0, 16))

        creds_content = ctk.CTkFrame(creds_frame, fg_color="transparent")
        creds_content.pack(fill="x", padx=16, pady=16)

        creds_title = ctk.CTkLabel(creds_content, text="Gmail Credentials",
                                  font=BODY_MEDIUM,
                                  text_color=self.colors['text_primary'])
        creds_title.pack(anchor="w", pady=(0, 12))

        # Two-column layout for credentials
        creds_columns = ctk.CTkFrame(creds_content, fg_color="transparent")
        creds_columns.pack(fill="x")

        # Left column
        left_creds = ctk.CTkFrame(creds_columns, fg_color="transparent")
        left_creds.pack(side="left", fill="x", expand=True, padx=(0, 8))

        gmail_label = ctk.CTkLabel(left_creds, text="Gmail Email:",
                                  font=BODY_SMALL,
                                  text_color=self.colors['text_secondary'])
        gmail_label.pack(anchor="w", pady=(0, 4))

        self.bulk_gmail_email = ctk.CTkEntry(left_creds,
                                            placeholder_text="your.email@gmail.com",
                                            height=40,
                                            corner_radius=8,
                                            border_width=1,
                                            border_color=self.colors['input_border'],
                                            fg_color=self.colors['input_bg'],
                                            text_color=self.colors['text_input'],
                                            font=BODY_MEDIUM)
        self.bulk_gmail_email.pack(fill="x")

        # Load default Gmail if set
        default_gmail = self.db.get_setting(self.app.current_user_id, 'default_gmail', '')
        if default_gmail:
            self.bulk_gmail_email.insert(0, default_gmail)

        # Right column
        right_creds = ctk.CTkFrame(creds_columns, fg_color="transparent")
        right_creds.pack(side="right", fill="x", expand=True, padx=(8, 0))

        password_label = ctk.CTkLabel(right_creds, text="App Password:",
                                     font=BODY_SMALL,
                                     text_color=self.colors['text_secondary'])
        password_label.pack(anchor="w", pady=(0, 4))

        self.bulk_app_password = ctk.CTkEntry(right_creds,
                                             placeholder_text="16-character app password",
                                             show="*",
                                             height=40,
                                             corner_radius=8,
                                             border_width=1,
                                             border_color=self.colors['input_border'],
                                             fg_color=self.colors['input_bg'],
                                             text_color=self.colors['text_input'],
                                             font=BODY_MEDIUM)
        self.bulk_app_password.pack(fill="x")

        # Recipients section
        recipients_label = ctk.CTkLabel(form_content, text="Recipients (one email per line):",
                                       font=BODY_SMALL,
                                       text_color=self.colors['text_secondary'])
        recipients_label.pack(anchor="w", pady=(16, 4))

        self.bulk_recipients = ctk.CTkTextbox(form_content,
                                             height=120,
                                             corner_radius=8,
                                             border_width=1,
                                             border_color=self.colors['input_border'],
                                             fg_color=self.colors['input_bg'],
                                             text_color=self.colors['text_input'],
                                             font=BODY_MEDIUM)
        self.bulk_recipients.pack(fill="x", pady=(0, 16))

        # Subject
        subject_label = ctk.CTkLabel(form_content, text="Subject:",
                                    font=BODY_SMALL,
                                    text_color=self.colors['text_secondary'])
        subject_label.pack(anchor="w", pady=(0, 4))

        self.bulk_subject = ctk.CTkEntry(form_content,
                                        placeholder_text="Email subject",
                                        height=40,
                                        corner_radius=8,
                                        border_width=1,
                                        border_color=self.colors['input_border'],
                                        fg_color=self.colors['input_bg'],
                                        text_color=self.colors['text_input'],
                                        font=BODY_MEDIUM)
        self.bulk_subject.pack(fill="x", pady=(0, 16))

        # Message
        message_label = ctk.CTkLabel(form_content, text="Message:",
                                    font=BODY_SMALL,
                                    text_color=self.colors['text_secondary'])
        message_label.pack(anchor="w", pady=(0, 4))

        self.bulk_email_body = ctk.CTkTextbox(form_content,
                                             height=150,
                                             corner_radius=8,
                                             border_width=1,
                                             border_color=self.colors['input_border'],
                                             fg_color=self.colors['input_bg'],
                                             text_color=self.colors['text_input'],
                                             font=BODY_MEDIUM)
        self.bulk_email_body.pack(fill="x", pady=(0, 16))

        # Progress section
        progress_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        progress_frame.pack(fill="x", pady=(0, 16))

        self.progress_bar = ctk.CTkProgressBar(progress_frame,
                                              height=8,
                                              corner_radius=4,
                                              fg_color=self.colors['border'],
                                              progress_color=self.colors['primary'])
        self.progress_bar.pack(fill="x", pady=(0, 8))
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(progress_frame, text="",
                                          font=BODY_SMALL,
                                          text_color=self.colors['text_secondary'])
        self.progress_label.pack(anchor="w")

        # Action buttons
        actions_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        actions_frame.pack(fill="x")

        validate_btn = ctk.CTkButton(actions_frame, text="✅ Validate Recipients",
                                    height=44,
                                    corner_radius=12,
                                    fg_color=self.colors['secondary'],
                                    text_color=self.colors['text_primary'],
                                    hover_color=self.colors['border'],
                                    font=BUTTON,
                                    command=self.validate_bulk_recipients)
        validate_btn.pack(side="left", padx=(0, 12))

        self.send_bulk_btn = ctk.CTkButton(actions_frame, text="📧 Send Bulk Emails",
                                          height=44,
                                          corner_radius=12,
                                          fg_color=self.colors['primary'],
                                          hover_color=self.colors['primary_hover'],
                                          font=BUTTON,
                                          command=self.send_bulk_emails)
        self.send_bulk_btn.pack(side="right")

    def validate_bulk_recipients(self):
        """Validate all bulk email recipients"""
        recipients_text = self.bulk_recipients.get("1.0", "end-1c").strip()
        if not recipients_text:
            show_toast(self, "Please enter at least one recipient", "error")
            return

        recipients = [email.strip() for email in recipients_text.split('\n') if email.strip()]
        invalid_emails = []

        for email in recipients:
            if not Validator.validate_email(email):
                invalid_emails.append(email)

        if invalid_emails:
            error_msg = f"Found {len(invalid_emails)} invalid email addresses:\n\n"
            error_msg += '\n'.join(invalid_emails[:10])
            if len(invalid_emails) > 10:
                error_msg += f"\n... and {len(invalid_emails) - 10} more"
            show_toast(self, error_msg, "error", 5000)
        else:
            show_toast(self, f"✅ All {len(recipients)} email addresses are valid!", "success")

    def send_bulk_emails(self):
        """Send bulk emails"""
        gmail_email = self.bulk_gmail_email.get().strip()
        app_password = self.bulk_app_password.get()
        recipients_text = self.bulk_recipients.get("1.0", "end-1c").strip()
        subject = self.bulk_subject.get().strip()
        message = self.bulk_email_body.get("1.0", "end-1c")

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
        self.progress_label.configure(text=f"Sending emails: {current}/{total}")
        self.update()

    def handle_bulk_send_result(self, results, subject):
        """Handle bulk email send results"""
        self.send_bulk_btn.configure(text="📧 Send Bulk Emails", state="normal")

        # Count results
        success_count = sum(1 for _, success, _ in results if success)
        failed_count = len(results) - success_count

        # Log all emails
        for recipient, success, _ in results:
            status = "sent" if success else "failed"
            self.db.log_email(self.app.current_user_id, recipient, subject, status)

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
        toast_type = "success" if success_count == len(results) else "warning"
        show_toast(self, result_message, toast_type, 5000)

    def setup_cleanup_view(self):
        """Setup folder cleanup view"""
        # Cleanup type selector
        type_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        type_frame.pack(fill="x", pady=(0, 24))

        type_title = ctk.CTkLabel(type_frame, text="Folder Cleanup",
                                 font=HEADING_MEDIUM,
                                 text_color=self.colors['text_primary'])
        type_title.pack(anchor="w", pady=(0, 16))

        # Cleanup type tabs
        self.cleanup_tabview = ctk.CTkTabview(type_frame,
                                             corner_radius=16,
                                             fg_color=self.colors['card'],
                                             segmented_button_fg_color=self.colors['surface'],
                                             segmented_button_selected_color=self.colors['primary'])
        self.cleanup_tabview.pack(fill="both", expand=True)

        # Add tabs
        self.cleanup_tabview.add("Quick Cleanup")
        self.cleanup_tabview.add("Scheduled Tasks")

        self.setup_quick_cleanup_content()
        self.setup_scheduled_cleanup_content()

    def setup_quick_cleanup_content(self):
        """Setup quick cleanup tab content"""
        quick_tab = self.cleanup_tabview.tab("Quick Cleanup")

        # Main container with padding
        main_container = ctk.CTkFrame(quick_tab, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=24, pady=24)

        # Form container
        form_container = ctk.CTkFrame(main_container, fg_color=self.colors['card'], corner_radius=16)
        form_container.pack(fill="both", expand=True)

        form_content = ctk.CTkFrame(form_container, fg_color="transparent")
        form_content.pack(fill="both", expand=True, padx=24, pady=24)

        # Form title
        form_title = ctk.CTkLabel(form_content, text="🗂️ Quick Folder Cleanup",
                                 font=HEADING_SMALL,
                                 text_color=self.colors['text_primary'])
        form_title.pack(anchor="w", pady=(0, 20))

        # Folder selection
        folder_frame = ctk.CTkFrame(form_content, fg_color=self.colors['surface'], corner_radius=12)
        folder_frame.pack(fill="x", pady=(0, 16))

        folder_content = ctk.CTkFrame(folder_frame, fg_color="transparent")
        folder_content.pack(fill="x", padx=16, pady=16)

        folder_label = ctk.CTkLabel(folder_content, text="Select Folder to Clean:",
                                   font=BODY_MEDIUM,
                                   text_color=self.colors['text_primary'])
        folder_label.pack(anchor="w", pady=(0, 8))

        folder_select_frame = ctk.CTkFrame(folder_content, fg_color="transparent")
        folder_select_frame.pack(fill="x")

        self.selected_folder = ctk.CTkEntry(folder_select_frame,
                                           placeholder_text="No folder selected",
                                           height=40,
                                           corner_radius=8,
                                           border_width=1,
                                           border_color=self.colors['border'],
                                           fg_color=self.colors['background'],
                                           font=BODY_MEDIUM,
                                           state="readonly")
        self.selected_folder.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ctk.CTkButton(folder_select_frame, text="📁 Browse",
                                  width=100,
                                  height=40,
                                  corner_radius=8,
                                  fg_color=self.colors['secondary'],
                                  text_color=self.colors['text_primary'],
                                  hover_color=self.colors['border'],
                                  font=BODY_MEDIUM,
                                  command=self.browse_folder)
        browse_btn.pack(side="right")

        # Quick cleanup options
        options_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        options_frame.pack(fill="x", pady=(0, 16))

        options_title = ctk.CTkLabel(options_frame, text="Cleanup Options:",
                                    font=BODY_MEDIUM,
                                    text_color=self.colors['text_primary'])
        options_title.pack(anchor="w", pady=(0, 12))

        # Simple options
        self.delete_old_var = ctk.BooleanVar(value=True)
        old_cb = ctk.CTkCheckBox(options_frame, text="Delete files older than 7 days",
                                variable=self.delete_old_var,
                                font=BODY_SMALL,
                                text_color=self.colors['text_secondary'])
        old_cb.pack(anchor="w", pady=4)

        self.delete_temp_var = ctk.BooleanVar(value=True)
        temp_cb = ctk.CTkCheckBox(options_frame, text="Delete temporary files (.tmp, .temp, .cache)",
                                 variable=self.delete_temp_var,
                                 font=BODY_SMALL,
                                 text_color=self.colors['text_secondary'])
        temp_cb.pack(anchor="w", pady=4)

        self.delete_empty_var = ctk.BooleanVar(value=True)
        empty_cb = ctk.CTkCheckBox(options_frame, text="Delete empty folders",
                                  variable=self.delete_empty_var,
                                  font=BODY_SMALL,
                                  text_color=self.colors['text_secondary'])
        empty_cb.pack(anchor="w", pady=4)

        # Warning
        warning_frame = ctk.CTkFrame(form_content, fg_color="#fef2f2", corner_radius=8)
        warning_frame.pack(fill="x", pady=(0, 16))

        warning_content = ctk.CTkFrame(warning_frame, fg_color="transparent")
        warning_content.pack(fill="x", padx=12, pady=12)

        warning_label = ctk.CTkLabel(warning_content,
                                    text="⚠️ Warning: Deleted files cannot be recovered. Please review carefully.",
                                    font=BODY_SMALL,
                                    text_color="#dc2626")
        warning_label.pack(anchor="w")

        # Action buttons
        actions_frame = ctk.CTkFrame(form_content, fg_color="transparent")
        actions_frame.pack(fill="x")

        advanced_btn = ctk.CTkButton(actions_frame, text="⚙️ Advanced Options",
                                    height=44,
                                    corner_radius=12,
                                    fg_color=self.colors['secondary'],
                                    text_color=self.colors['text_primary'],
                                    hover_color=self.colors['border'],
                                    font=BUTTON,
                                    command=self.show_advanced_cleanup)
        advanced_btn.pack(side="left", padx=(0, 12))

        cleanup_btn = ctk.CTkButton(actions_frame, text="🧹 Start Cleanup",
                                   height=44,
                                   corner_radius=12,
                                   fg_color=self.colors['primary'],
                                   hover_color=self.colors['primary_hover'],
                                   font=BUTTON,
                                   command=self.start_quick_cleanup)
        cleanup_btn.pack(side="right")

    def browse_folder(self):
        """Browse for folder to clean"""
        folder = filedialog.askdirectory(title="Select Folder to Clean")
        if folder:
            self.selected_folder.configure(state="normal")
            self.selected_folder.delete(0, "end")
            self.selected_folder.insert(0, folder)
            self.selected_folder.configure(state="readonly")

    def show_advanced_cleanup(self):
        """Show advanced cleanup options dialog"""
        folder_path = self.selected_folder.get()
        if not folder_path:
            show_toast(self, "Please select a folder first", "error")
            return

        dialog = CleanupOptionsDialog(self, folder_path)
        self.wait_window(dialog)

        if dialog.result:
            # Perform advanced cleanup
            self.perform_advanced_cleanup(folder_path, dialog.result)

    def start_quick_cleanup(self):
        """Start quick cleanup with basic options"""
        folder_path = self.selected_folder.get()
        if not folder_path:
            messagebox.showerror("Error", "Please select a folder first")
            return

        # Create basic cleanup options
        options = FileCleanupOptions(
            delete_old_files=self.delete_old_var.get(),
            days_old=7,
            delete_temp_files=self.delete_temp_var.get(),
            delete_log_files=False,
            delete_large_files=False,
            large_file_size=100,
            delete_empty_folders=self.delete_empty_var.get()
        )

        self.perform_advanced_cleanup(folder_path, options)

    def perform_advanced_cleanup(self, folder_path, options):
        """Perform cleanup with given options"""
        if not messagebox.askyesno("Confirm Cleanup",
                                  f"Start cleanup of:\n{folder_path}\n\n" +
                                  "This action cannot be undone. Continue?"):
            return

        # Show progress dialog
        progress_window = ctk.CTkToplevel(self)
        progress_window.title("Cleaning Folder...")
        progress_window.geometry("400x150")
        progress_window.transient(self)
        progress_window.grab_set()

        progress_label = ctk.CTkLabel(progress_window, text="Analyzing folder...")
        progress_label.pack(pady=20)

        progress_bar = ctk.CTkProgressBar(progress_window)
        progress_bar.pack(pady=10, padx=20, fill="x")
        progress_bar.set(0)

        def cleanup_in_thread():
            try:
                result = AdvancedFolderCleaner.perform_cleanup(folder_path, options)
                self.after(0, lambda: self.handle_cleanup_result(result, progress_window))
            except Exception as e:
                self.after(0, lambda: self.handle_cleanup_error(str(e), progress_window))

        # Start cleanup in background thread
        thread = threading.Thread(target=cleanup_in_thread, daemon=True)
        thread.start()

        # Animate progress bar
        def animate_progress():
            current = progress_bar.get()
            if current < 0.9:
                progress_bar.set(current + 0.1)
                self.after(200, animate_progress)

        animate_progress()

    def handle_cleanup_result(self, result, progress_window):
        """Handle cleanup completion"""
        progress_window.destroy()

        if result['success']:
            size_mb = result['total_size_freed'] / (1024 * 1024)
            message = f"Cleanup completed successfully!\n\n"
            message += f"📁 Files deleted: {result['files_deleted']}\n"
            message += f"📂 Folders deleted: {result['folders_deleted']}\n"
            message += f"💾 Space freed: {size_mb:.1f} MB\n"

            if result['errors']:
                message += f"\n⚠️ Errors: {len(result['errors'])}"

            show_toast(self, message, "success", 5000)
        else:
            show_toast(self, f"Cleanup failed: {result.get('error', 'Unknown error')}", "error")

    def handle_cleanup_error(self, error, progress_window):
        """Handle cleanup error"""
        progress_window.destroy()
        messagebox.showerror("Cleanup Error", f"An error occurred during cleanup:\n{error}")

    def setup_scheduled_cleanup_content(self):
        """Setup scheduled cleanup tab content"""
        scheduled_tab = self.cleanup_tabview.tab("Scheduled Tasks")

        # Main container with padding
        main_container = ctk.CTkFrame(scheduled_tab, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=24, pady=24)

        # Info message
        info_frame = ctk.CTkFrame(main_container, fg_color=self.colors['card'], corner_radius=16)
        info_frame.pack(fill="x")

        info_content = ctk.CTkFrame(info_frame, fg_color="transparent")
        info_content.pack(fill="x", padx=24, pady=24)

        info_title = ctk.CTkLabel(info_content, text="⏰ Scheduled Cleanup Tasks",
                                 font=HEADING_SMALL,
                                 text_color=self.colors['text_primary'])
        info_title.pack(anchor="w", pady=(0, 12))

        info_desc = ctk.CTkLabel(info_content,
                                text="Scheduled cleanup functionality would allow you to set up automatic folder cleaning at regular intervals. This feature is available in the full version.",
                                font=BODY_MEDIUM,
                                text_color=self.colors['text_secondary'],
                                wraplength=600)
        info_desc.pack(anchor="w")

    def setup_logs_view(self):
        """Setup activity logs view"""
        # Main container
        main_container = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        main_container.pack(fill="both", expand=True)

        # Stats cards row
        stats_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        stats_frame.pack(fill="x", pady=(0, 24))

        # Get email statistics
        email_stats = self.db.get_email_stats(self.app.current_user_id)
        total_emails = sum(email_stats.values())
        sent_emails = email_stats.get('sent', 0)
        failed_emails = email_stats.get('failed', 0)

        # Stats cards
        stats_cards = [
            ("📧", "Total Emails", str(total_emails), self.colors['primary']),
            ("✅", "Sent Successfully", str(sent_emails), self.colors['success']),
            ("❌", "Failed", str(failed_emails), self.colors['error']),
            ("📊", "Success Rate", f"{(sent_emails/total_emails*100):.1f}%" if total_emails > 0 else "0%", self.colors['accent'])
        ]

        for i, (icon, title, value, color) in enumerate(stats_cards):
            card = self.create_stats_card(stats_frame, icon, title, value, color)
            card.pack(side="left", fill="x", expand=True, padx=(0, 12) if i < 3 else (0, 0))

        # Logs section
        logs_frame = ctk.CTkFrame(main_container, fg_color=self.colors['card'], corner_radius=16)
        logs_frame.pack(fill="both", expand=True)

        logs_content = ctk.CTkFrame(logs_frame, fg_color="transparent")
        logs_content.pack(fill="both", expand=True, padx=24, pady=24)

        # Logs header
        header_frame = ctk.CTkFrame(logs_content, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 16))

        logs_title = ctk.CTkLabel(header_frame, text="📋 Recent Activity",
                                 font=HEADING_SMALL,
                                 text_color=self.colors['text_primary'])
        logs_title.pack(side="left")

        refresh_btn = ctk.CTkButton(header_frame, text="🔄 Refresh",
                                   width=100,
                                   height=32,
                                   corner_radius=8,
                                   fg_color=self.colors['secondary'],
                                   text_color=self.colors['text_primary'],
                                   hover_color=self.colors['border'],
                                   font=BODY_SMALL,
                                   command=self.refresh_logs)
        refresh_btn.pack(side="right")

        # Logs table
        self.setup_logs_table(logs_content)

    def create_stats_card(self, parent, icon, title, value, color):
        """Create a statistics card"""
        card = ctk.CTkFrame(parent, fg_color=self.colors['card'], corner_radius=12)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16, pady=16)

        # Icon and value row
        top_row = ctk.CTkFrame(content, fg_color="transparent")
        top_row.pack(fill="x", pady=(0, 8))

        icon_label = ctk.CTkLabel(top_row, text=icon,
                                 font=ctk.CTkFont(size=24))
        icon_label.pack(side="left")

        value_label = ctk.CTkLabel(top_row, text=value,
                                  font=HEADING_MEDIUM,
                                  text_color=color)
        value_label.pack(side="right")

        # Title
        title_label = ctk.CTkLabel(content, text=title,
                                  font=BODY_SMALL,
                                  text_color=self.colors['text_secondary'])
        title_label.pack(anchor="w")

        return card

    def setup_logs_table(self, parent):
        """Setup the logs table"""
        # Table container
        table_frame = ctk.CTkFrame(parent, fg_color=self.colors['surface'], corner_radius=12)
        table_frame.pack(fill="both", expand=True)

        # Table header
        header_frame = ctk.CTkFrame(table_frame, fg_color=self.colors['border'], corner_radius=12)
        header_frame.pack(fill="x", padx=2, pady=(2, 0))

        header_content = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_content.pack(fill="x", padx=16, pady=12)

        # Header columns
        headers = [("Date/Time", 0.25), ("Recipient", 0.35), ("Subject", 0.25), ("Status", 0.15)]

        for header, width in headers:
            label = ctk.CTkLabel(header_content, text=header,
                                font=BODY_MEDIUM,
                                text_color=self.colors['text_primary'])
            label.pack(side="left", fill="x", expand=True if width > 0.2 else False)

        # Scrollable content
        self.logs_scroll = ctk.CTkScrollableFrame(table_frame,
                                                 fg_color="transparent",
                                                 scrollbar_button_color=self.colors['border'],
                                                 scrollbar_button_hover_color=self.colors['text_secondary'])
        self.logs_scroll.pack(fill="both", expand=True, padx=2, pady=(0, 2))

        self.load_email_logs()

    def load_email_logs(self):
        """Load and display email logs"""
        # Clear existing logs
        for widget in self.logs_scroll.winfo_children():
            widget.destroy()

        # Get email logs
        logs = self.db.get_email_logs(self.app.current_user_id, limit=50)

        if not logs:
            # No logs message
            no_logs_frame = ctk.CTkFrame(self.logs_scroll, fg_color="transparent")
            no_logs_frame.pack(fill="x", pady=20)

            no_logs_label = ctk.CTkLabel(no_logs_frame,
                                        text="📭 No email activity yet\n\nSend some emails to see logs here!",
                                        font=BODY_MEDIUM,
                                        text_color=self.colors['text_secondary'],
                                        justify="center")
            no_logs_label.pack()
            return

        # Display logs
        for i, (log_id, recipient, subject, status, sent_at) in enumerate(logs):
            self.create_log_row(i, recipient, subject, status, sent_at)

    def create_log_row(self, index, recipient, subject, status, sent_at):
        """Create a log table row"""
        # Alternate row colors
        bg_color = self.colors['background'] if index % 2 == 0 else self.colors['surface']

        row_frame = ctk.CTkFrame(self.logs_scroll, fg_color=bg_color, corner_radius=8)
        row_frame.pack(fill="x", pady=1, padx=4)

        row_content = ctk.CTkFrame(row_frame, fg_color="transparent")
        row_content.pack(fill="x", padx=16, pady=8)

        # Format date
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(sent_at.replace('Z', '+00:00'))
            formatted_date = dt.strftime("%m/%d %H:%M")
        except:
            formatted_date = sent_at[:16] if len(sent_at) > 16 else sent_at

        # Date column
        date_label = ctk.CTkLabel(row_content, text=formatted_date,
                                 font=BODY_SMALL,
                                 text_color=self.colors['text_secondary'],
                                 width=120)
        date_label.pack(side="left")

        # Recipient column
        recipient_text = recipient[:30] + "..." if len(recipient) > 30 else recipient
        recipient_label = ctk.CTkLabel(row_content, text=recipient_text,
                                      font=BODY_SMALL,
                                      text_color=self.colors['text_primary'],
                                      width=200)
        recipient_label.pack(side="left", padx=(20, 0))

        # Subject column
        subject_text = subject[:25] + "..." if len(subject) > 25 else subject
        subject_label = ctk.CTkLabel(row_content, text=subject_text,
                                    font=BODY_SMALL,
                                    text_color=self.colors['text_primary'],
                                    width=150)
        subject_label.pack(side="left", padx=(20, 0))

        # Status column
        status_color = self.colors['success'] if status == 'sent' else self.colors['error']
        status_text = "✅ Sent" if status == 'sent' else "❌ Failed"
        status_label = ctk.CTkLabel(row_content, text=status_text,
                                   font=BODY_SMALL,
                                   text_color=status_color,
                                   width=80)
        status_label.pack(side="right")

    def refresh_logs(self):
        """Refresh the logs display"""
        self.load_email_logs()

        # Also refresh stats
        if hasattr(self, 'content_frame'):
            # Clear and reload the entire logs view
            for widget in self.content_frame.winfo_children():
                widget.destroy()
            self.setup_logs_view()

    def setup_settings_view(self):
        """Setup settings view"""
        from frontend import SettingsWindow

        # Create settings window with callback
        settings_window = SettingsWindow(self, self.app)

        # Wait for window to close and then refresh API key
        def check_window_closed():
            try:
                if settings_window.winfo_exists():
                    self.after(100, check_window_closed)
                else:
                    # Window closed, refresh API key
                    self.refresh_api_key()
            except:
                # Window was destroyed, refresh API key
                self.refresh_api_key()

        self.after(100, check_window_closed)

class CleanupOptionsDialog(ctk.CTkToplevel):
    """Advanced cleanup options dialog"""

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
        """Setup cleanup options UI"""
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

        self.result = FileCleanupOptions(
            delete_old_files=self.delete_old_var.get(),
            days_old=days_old,
            delete_temp_files=self.delete_temp_var.get(),
            delete_log_files=self.delete_log_var.get(),
            delete_large_files=self.delete_large_var.get(),
            large_file_size=large_size,
            delete_empty_folders=self.delete_empty_var.get()
        )

        self.destroy()

    def cancel(self):
        """Cancel cleanup"""
        self.result = None
        self.destroy()
