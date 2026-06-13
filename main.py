import os
import logging
import customtkinter as ctk
from tkinter import messagebox

# Import configuration and initialize fonts
from config import AppConfig, theme_manager, init_fonts

# Import core components
from database import DatabaseManager
from backend import SessionManager
from frontend import LoginFrame, DashboardFrame, show_toast

class TaskFlowApp(ctk.CTk):
    """Main application class that manages the entire TaskFlow AI application"""
    
    def __init__(self):
        super().__init__()
        
        # Initialize fonts after tkinter root is created
        init_fonts()
        
        # Configure logging
        logging.basicConfig(
            level=getattr(logging, AppConfig.LOG_LEVEL),
            format=AppConfig.LOG_FORMAT
        )
        
        # Configure modern window
        self.title(AppConfig.WINDOW_TITLE)
        self.geometry(AppConfig.WINDOW_SIZE)
        self.minsize(*AppConfig.MIN_WINDOW_SIZE)
        
        # Set window appearance
        colors = theme_manager.get_colors()
        self.configure(fg_color=colors['background'])
        
        # Register for theme updates
        theme_manager.register_callback(self.on_theme_change)
        
        # Center window on screen
        self.center_window()
        
        # Initialize application state
        self.current_user_id = None
        self.current_user_email = None
        self.session_manager = SessionManager()
        
        # Initialize UI frames
        self.login_frame = None
        self.dashboard_frame = None
        
        # Initialize database
        self.init_database()
        
        # Check for existing session and show appropriate UI
        self.check_session()
        
        # Set up window close handler
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def init_database(self):
        """Initialize database connection and create tables if needed"""
        try:
            # Test database connection
            db = DatabaseManager()
            db_info = db.get_database_info()
            logging.info(f"Database initialized successfully. Tables: {db_info}")
            db.close()
        except Exception as e:
            logging.error(f"Database initialization failed: {e}")
            messagebox.showerror("Database Error", 
                               f"Failed to initialize database: {e}\n\n"
                               "The application may not function properly.")
    
    def on_theme_change(self, theme):
        """Handle theme changes"""
        colors = theme_manager.get_colors()
        self.configure(fg_color=colors['background'])
        
        # Force update of all child widgets
        self.update_idletasks()
    
    def center_window(self):
        """Center the window on the screen"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
    
    def check_session(self):
        """Check for existing valid session and show appropriate UI"""
        try:
            session = self.session_manager.get_session()
            if session:
                self.current_user_id = session['user_id']
                self.current_user_email = session['email']
                logging.info(f"Valid session found for user: {self.current_user_email}")
                self.show_dashboard()
            else:
                logging.info("No valid session found, showing login")
                self.show_login()
        except Exception as e:
            logging.error(f"Session check failed: {e}")
            self.show_login()
    
    def show_login(self):
        """Show the login interface"""
        try:
            # Destroy existing dashboard frame if it exists
            if self.dashboard_frame:
                self.dashboard_frame.destroy()
                self.dashboard_frame = None
            
            # Create and show login frame
            self.login_frame = LoginFrame(self, self)
            self.login_frame.pack(fill="both", expand=True)
            
            # Force update to ensure the frame is displayed
            self.update_idletasks()
            
            logging.info("Login interface displayed")
            
        except Exception as e:
            logging.error(f"Failed to show login: {e}")
            messagebox.showerror("UI Error", f"Failed to display login interface: {e}")
    
    def show_dashboard(self):
        """Show the main dashboard interface"""
        try:
            # Destroy existing login frame if it exists
            if self.login_frame:
                self.login_frame.destroy()
                self.login_frame = None
            
            # Create and show dashboard frame
            self.dashboard_frame = DashboardFrame(self, self)
            self.dashboard_frame.pack(fill="both", expand=True)
            
            # Force update to ensure the frame is displayed
            self.update_idletasks()
            
            logging.info(f"Dashboard displayed for user: {self.current_user_email}")
            
        except Exception as e:
            logging.error(f"Failed to show dashboard: {e}")
            messagebox.showerror("UI Error", f"Failed to display dashboard: {e}")
            # Fallback to login if dashboard fails
            self.show_login()
    
    def logout(self):
        """Logout user and return to login screen"""
        try:
            if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
                # Clear user state
                user_email = self.current_user_email
                self.current_user_id = None
                self.current_user_email = None
                
                # Destroy session
                self.session_manager.destroy_session()
                
                # Remove saved credentials
                if os.path.exists(AppConfig.CONFIG_FILE):
                    os.remove(AppConfig.CONFIG_FILE)
                
                # Stop any running background tasks
                if self.dashboard_frame and hasattr(self.dashboard_frame, 'folder_cleaner'):
                    self.dashboard_frame.folder_cleaner.stop_all_tasks()
                
                # Show login screen
                self.show_login()

                logging.info(f"User logged out: {user_email}")
                show_toast(self, "You have been logged out successfully", "success")
                
        except Exception as e:
            logging.error(f"Logout failed: {e}")
            show_toast(self, f"Failed to logout properly: {e}", "error")
    
    def on_closing(self):
        """Handle application closing"""
        try:
            if messagebox.askyesno("Exit", "Are you sure you want to exit TaskFlow AI?"):
                # Stop all background tasks
                if self.dashboard_frame and hasattr(self.dashboard_frame, 'folder_cleaner'):
                    self.dashboard_frame.folder_cleaner.stop_all_tasks()
                
                # Close database connections
                try:
                    if hasattr(self, 'login_frame') and self.login_frame and hasattr(self.login_frame, 'db'):
                        self.login_frame.db.close()
                    if hasattr(self, 'dashboard_frame') and self.dashboard_frame and hasattr(self.dashboard_frame, 'db'):
                        self.dashboard_frame.db.close()
                except:
                    pass
                
                logging.info("Application closing")
                self.destroy()
                
        except Exception as e:
            logging.error(f"Error during application close: {e}")
            self.destroy()  # Force close if there's an error
    
    def handle_error(self, error_type, error_message, details=None):
        """Centralized error handling"""
        logging.error(f"{error_type}: {error_message}")
        if details:
            logging.error(f"Details: {details}")
        
        # Show user-friendly error message
        messagebox.showerror(error_type, error_message)
    
    def get_user_info(self):
        """Get current user information"""
        return {
            'user_id': self.current_user_id,
            'email': self.current_user_email,
            'is_logged_in': self.current_user_id is not None
        }

    def show_toast(self, message, toast_type="info", duration=3000):
        """Show toast notification"""
        show_toast(self, message, toast_type, duration)

def main():
    """Main application entry point"""
    try:
        # Create and configure the application
        app = TaskFlowApp()
        
        # Set application icon if available
        try:
            if os.path.exists("icon.ico"):
                app.iconbitmap("icon.ico")
        except Exception as e:
            logging.warning(f"Could not set application icon: {e}")
        
        # Log application startup
        logging.info(f"TaskFlow AI {AppConfig.APP_VERSION} starting...")
        
        # Run the application
        app.mainloop()
        
        logging.info("TaskFlow AI application ended")
        
    except Exception as e:
        logging.critical(f"Critical application error: {e}")
        try:
            messagebox.showerror("Critical Error", 
                               f"A critical error occurred:\n{e}\n\n"
                               "The application will now close.")
        except:
            pass  # If even messagebox fails, just exit

if __name__ == "__main__":
    main()
