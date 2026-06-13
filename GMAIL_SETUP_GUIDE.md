# Gmail App Password Setup Guide

## Overview
This application uses Gmail's SMTP service to send emails. For security reasons, Gmail requires App Passwords instead of your regular password when using third-party applications.

## Step-by-Step Setup

### 1. Enable 2-Factor Authentication
Before you can create an App Password, you must have 2-Factor Authentication enabled on your Google account.

1. Go to [Google Account Settings](https://myaccount.google.com)
2. Click on "Security" in the left sidebar
3. Under "Signing in to Google", click on "2-Step Verification"
4. Follow the prompts to enable 2-Step Verification if not already enabled

### 2. Generate App Password

1. Still in the Security section, scroll down to "Signing in to Google"
2. Click on "App passwords" (this option only appears if 2-Step Verification is enabled)
3. You may need to sign in again for security
4. In the "Select app" dropdown, choose "Mail"
5. In the "Select device" dropdown, choose "Other (Custom name)"
6. Enter a name like "TaskFlow AI Email App"
7. Click "Generate"
8. Google will display a 16-character password (like: abcd efgh ijkl mnop)
9. **Copy this password immediately** - you won't be able to see it again

### 3. Use in the Application

1. Open the TaskFlow AI application
2. Navigate to the Email Automation section
3. In the "Gmail Email" field, enter your full Gmail address (e.g., yourname@gmail.com)
4. In the "Gmail App Password" field, enter the 16-character password you generated
5. Click "Test Gmail Connection" to verify the setup works
6. If successful, you can now send emails through the application

## Important Notes

- **Never use your regular Gmail password** in third-party applications
- **Keep your App Password secure** - treat it like a password
- You can revoke App Passwords anytime from your Google Account settings
- Each App Password is unique to the application/device you create it for
- App Passwords bypass 2-Factor Authentication for that specific application

## Troubleshooting

### "Invalid credentials" error
- Double-check that you're using the App Password, not your regular password
- Ensure there are no extra spaces when copying the App Password
- Verify that 2-Step Verification is enabled on your account

### "Less secure app access" error
- This shouldn't occur with App Passwords, but if it does:
- Go to Google Account Settings > Security
- Look for "Less secure app access" and turn it ON (not recommended for regular use)

### Connection timeout
- Check your internet connection
- Verify that your firewall isn't blocking the application
- Try again after a few minutes

## Security Best Practices

1. **Use App Passwords only** - Never use your main Google password
2. **Create unique App Passwords** - Use different passwords for different applications
3. **Revoke unused passwords** - Remove App Passwords for applications you no longer use
4. **Monitor account activity** - Regularly check your Google Account activity
5. **Keep the application updated** - Ensure you're using the latest version

## Support

If you continue to have issues:
1. Verify all steps above have been completed correctly
2. Try generating a new App Password
3. Check Google's official documentation on App Passwords
4. Ensure your Gmail account doesn't have any security restrictions

---

**Remember**: The 16-character App Password is what you'll use in the application, not your regular Gmail password!
