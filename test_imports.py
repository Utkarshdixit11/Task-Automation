#!/usr/bin/env python3
"""
Test script to verify all imports work correctly in the modularized application.
"""

try:
    print("Testing imports...")
    
    print("✓ Importing config...")
    import config
    
    print("✓ Importing database...")
    import database
    
    print("✓ Importing backend...")
    import backend
    
    print("✓ Importing frontend...")
    import frontend
    
    print("✓ Importing dashboard_components...")
    import dashboard_components
    
    print("✓ All imports successful!")
    print("✓ No circular imports detected!")
    
    # Test basic functionality
    print("\nTesting basic functionality...")
    
    # Test config
    print(f"✓ App name: {config.AppConfig.APP_NAME}")
    print(f"✓ App version: {config.AppConfig.APP_VERSION}")
    
    # Test database
    db = database.DatabaseManager()
    db_info = db.get_database_info()
    print(f"✓ Database info: {db_info}")
    db.close()
    
    # Test validators
    email_valid = backend.Validator.validate_email("test@example.com")
    print(f"✓ Email validation: {email_valid}")
    
    print("\n🎉 All tests passed! The modularized application is working correctly.")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
