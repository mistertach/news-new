#!/usr/bin/env python3

import os
import sys
from user_manager import user_manager

def setup_admin_user():
    """Create an initial admin user for testing."""
    
    print("Setting up initial admin user...")
    
    email = input("Enter admin email: ").strip()
    if not email:
        print("Email is required")
        return
    
    name = input("Enter admin name: ").strip()
    if not name:
        name = "Admin User"
    
    password = input("Enter admin password: ").strip()
    if not password:
        print("Password is required")
        return
    
    try:
        success = user_manager.create_user(email, password, name, is_admin=True)
        if success:
            print(f"✅ Admin user created successfully!")
            print(f"   Email: {email}")
            print(f"   Name: {name}")
            print(f"   Admin: Yes")
        else:
            print("❌ User already exists")
    except Exception as e:
        print(f"❌ Error creating user: {e}")

if __name__ == "__main__":
    setup_admin_user()
