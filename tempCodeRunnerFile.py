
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
