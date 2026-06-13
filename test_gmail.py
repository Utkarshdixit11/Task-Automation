#!/usr/bin/env python3
"""
Test script for Gmail App Password functionality
This script helps you test your Gmail App Password setup before using the main application.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import re

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def test_gmail_connection(email, app_password):
    """Test Gmail connection with app password"""
    try:
        print(f"Testing connection to Gmail with email: {email}")
        
        # Create SMTP connection
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        
        # Attempt login
        server.login(email, app_password)
        server.quit()
        
        print("✅ SUCCESS: Gmail connection test passed!")
        print("Your Gmail App Password is working correctly.")
        return True
        
    except smtplib.SMTPAuthenticationError:
        print("❌ FAILED: Authentication error")
        print("This usually means:")
        print("  • You're using your regular password instead of App Password")
        print("  • The App Password is incorrect")
        print("  • 2-Factor Authentication is not enabled")
        return False
        
    except smtplib.SMTPException as e:
        print(f"❌ FAILED: SMTP error - {str(e)}")
        return False
        
    except Exception as e:
        print(f"❌ FAILED: Connection error - {str(e)}")
        print("This could be due to:")
        print("  • Internet connection issues")
        print("  • Firewall blocking the connection")
        print("  • Gmail servers temporarily unavailable")
        return False

def send_test_email(sender_email, app_password, recipient_email):
    """Send a test email"""
    try:
        print(f"Sending test email from {sender_email} to {recipient_email}")
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg['Subject'] = "Test Email from TaskFlow AI"
        
        body = """This is a test email sent from the TaskFlow AI application.

If you received this email, your Gmail App Password setup is working correctly!

You can now use the TaskFlow AI application to send emails through your Gmail account.

Best regards,
TaskFlow AI"""
        
        msg.attach(MIMEText(body, 'plain'))
        
        # Send email
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.send_message(msg)
        server.quit()
        
        print("✅ SUCCESS: Test email sent successfully!")
        print(f"Check the inbox of {recipient_email} for the test email.")
        return True
        
    except Exception as e:
        print(f"❌ FAILED: Could not send test email - {str(e)}")
        return False

def main():
    """Main test function"""
    print("=" * 60)
    print("Gmail App Password Test Script")
    print("=" * 60)
    print()
    
    # Get user input
    print("Please enter your Gmail credentials:")
    email = input("Gmail Email: ").strip()
    
    if not validate_email(email):
        print("❌ Invalid email format. Please enter a valid Gmail address.")
        return
    
    app_password = input("Gmail App Password (16 characters): ").strip()
    
    if len(app_password) != 16:
        print("⚠️  Warning: App passwords are typically 16 characters long.")
        print("Make sure you're using the App Password, not your regular password.")
    
    print()
    print("-" * 60)
    
    # Test connection
    print("Step 1: Testing Gmail connection...")
    if not test_gmail_connection(email, app_password):
        print()
        print("Connection test failed. Please check your credentials and try again.")
        print()
        print("Setup instructions:")
        print("1. Go to myaccount.google.com")
        print("2. Security → 2-Step Verification (enable if needed)")
        print("3. Security → App passwords")
        print("4. Generate password for 'Mail' application")
        print("5. Use the 16-character password here")
        return
    
    print()
    print("-" * 60)
    
    # Ask if user wants to send test email
    send_test = input("Do you want to send a test email? (y/n): ").strip().lower()
    
    if send_test in ['y', 'yes']:
        recipient = input("Recipient email address: ").strip()
        
        if not validate_email(recipient):
            print("❌ Invalid recipient email format.")
            return
        
        print()
        print("Step 2: Sending test email...")
        send_test_email(email, app_password, recipient)
    
    print()
    print("=" * 60)
    print("Test completed!")
    print()
    print("If all tests passed, you can now use these credentials")
    print("in the TaskFlow AI application to send emails.")
    print("=" * 60)

if __name__ == "__main__":
    main()
