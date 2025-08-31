import json
import os
import bcrypt
from typing import Dict, List, Optional, Any
import secrets

class UserManager:
    def __init__(self, users_dir: str = "users"):
        self.users_dir = users_dir
        os.makedirs(users_dir, exist_ok=True)
    
    def _get_user_file(self, email: str) -> str:
        safe_email = email.replace("@", "_at_").replace(".", "_dot_")
        return os.path.join(self.users_dir, f"{safe_email}.json")
    
    def create_user(self, email: str, password: str, name: str, is_admin: bool = False) -> bool:
        """Create a new user with hashed password."""
        user_file = self._get_user_file(email)
        
        if os.path.exists(user_file):
            return False
        
        # Hash password if provided, otherwise create empty password_hash
        if password:
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        else:
            password_hash = ""
        
        # Default user config - simplified structure
        user_data = {
            "email": email,
            "name": name,
            "password_hash": password_hash,
            "isAdmin": is_admin,
            "category_preferences": [],  # List of selected categories
            "email_preferences": {},  # Email delivery settings
            "created_at": self._get_timestamp(),
            "last_login": None
        }
        
        with open(user_file, 'w') as f:
            json.dump(user_data, f, indent=2)
        
        return True
    
    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user and return user data if successful."""
        user_file = self._get_user_file(email)
        
        if not os.path.exists(user_file):
            return None
        
        with open(user_file, 'r') as f:
            user_data = json.load(f)
        
        # Check if user has no password set (empty password_hash)
        if not user_data.get('password_hash'):
            # Return user data with special flag indicating password needs to be set
            result = user_data.copy()
            result.pop('password_hash', None)
            result['needs_password'] = True
            return result
        
        if bcrypt.checkpw(password.encode('utf-8'), user_data['password_hash'].encode('utf-8')):
            # Update last login
            user_data['last_login'] = self._get_timestamp()
            with open(user_file, 'w') as f:
                json.dump(user_data, f, indent=2)
            
            # Remove password hash from returned data
            user_data.pop('password_hash', None)
            return user_data
        
        return None
    
    def get_user(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user data without authentication."""
        user_file = self._get_user_file(email)
        
        if not os.path.exists(user_file):
            return None
        
        with open(user_file, 'r') as f:
            user_data = json.load(f)
        
        # Remove password hash from returned data
        user_data.pop('password_hash', None)
        return user_data
    
    def update_user_config(self, email: str, config: Dict[str, Any]) -> bool:
        """Update user-specific configuration."""
        user_file = self._get_user_file(email)
        
        if not os.path.exists(user_file):
            return False
        
        with open(user_file, 'r') as f:
            user_data = json.load(f)
        
        # Update config fields
        # Define all allowed config keys - simplified structure
        allowed_keys = [
            'category_preferences', 'email_preferences'
        ]
        for key in allowed_keys:
            if key in config:
                user_data[key] = config[key]
        
        with open(user_file, 'w') as f:
            json.dump(user_data, f, indent=2)
        
        return True
    
    def get_all_users(self) -> List[Dict[str, Any]]:
        """Get all users (admin only)."""
        users = []
        for filename in os.listdir(self.users_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.users_dir, filename)
                with open(filepath, 'r') as f:
                    user_data = json.load(f)
                    user_data.pop('password_hash', None)
                    users.append(user_data)
        return users
    
    def delete_user(self, email: str) -> bool:
        """Delete a user."""
        user_file = self._get_user_file(email)
        
        if os.path.exists(user_file):
            os.remove(user_file)
            return True
        return False
    
    def update_last_login(self, email: str) -> bool:
        """Update user's last login timestamp."""
        user_file = self._get_user_file(email)
        
        if not os.path.exists(user_file):
            return False
        
        with open(user_file, 'r') as f:
            user_data = json.load(f)
        
        user_data['last_login'] = self._get_timestamp()
        
        with open(user_file, 'w') as f:
            json.dump(user_data, f, indent=2)
        
        return True
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()

# Global user manager instance
user_manager = UserManager()
