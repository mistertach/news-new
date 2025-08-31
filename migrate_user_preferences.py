#!/usr/bin/env python3
import json
import os
import sys
from typing import Dict, Any

def migrate_user_preferences(users_dir: str = "users"):
    """
    Migrate users from legacy category_keywords structure to category_preferences.
    This script:
    1. Reads all user JSON files
    2. For each user, extracts categories from category_keywords
    3. Sets these as category_preferences if not already present
    4. Removes the legacy category_keywords field
    5. Saves the updated user data
    """
    print(f"Starting migration of user preferences in {users_dir}...")
    
    # Check if directory exists
    if not os.path.isdir(users_dir):
        print(f"Error: Directory '{users_dir}' not found.")
        return False
    
    # Get all JSON files
    user_files = [f for f in os.listdir(users_dir) if f.endswith('.json')]
    
    if not user_files:
        print(f"No user files found in {users_dir}.")
        return False
    
    print(f"Found {len(user_files)} user files to process.")
    migrated_count = 0
    
    for user_file in user_files:
        file_path = os.path.join(users_dir, user_file)
        print(f"Processing {user_file}...")
        
        try:
            # Read user data
            with open(file_path, 'r') as f:
                user_data = json.load(f)
            
            # Check if migration is needed
            if 'category_keywords' in user_data:
                # Extract categories from category_keywords
                categories = list(user_data.get('category_keywords', {}).keys())
                
                # Set category_preferences if not already present
                if 'category_preferences' not in user_data or not user_data['category_preferences']:
                    user_data['category_preferences'] = categories
                    print(f"  Added {len(categories)} categories to preferences.")
                
                # Remove legacy field
                del user_data['category_keywords']
                print("  Removed legacy category_keywords field.")
                
                # Remove category_order if present
                if 'category_order' in user_data:
                    del user_data['category_order']
                    print("  Removed legacy category_order field.")
                
                # Save updated user data
                with open(file_path, 'w') as f:
                    json.dump(user_data, f, indent=2)
                
                migrated_count += 1
                print(f"  Successfully migrated {user_file}.")
            else:
                print(f"  No migration needed for {user_file}.")
            
        except Exception as e:
            print(f"  Error processing {user_file}: {e}")
    
    print(f"\nMigration complete. {migrated_count} of {len(user_files)} files migrated.")
    return True

if __name__ == "__main__":
    users_dir = "users"
    if len(sys.argv) > 1:
        users_dir = sys.argv[1]
    
    success = migrate_user_preferences(users_dir)
    sys.exit(0 if success else 1)
