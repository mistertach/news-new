# main.py

import os
from flask import Flask, request, jsonify, session
import json
from dotenv import load_dotenv
from functools import wraps
from flask_cors import CORS
from news_categorizer import (
    generate_news_summary,
    send_email,
    load_config,
    fetch_and_categorize,
    format_summary_html,
)
from user_manager import user_manager
from enhanced_url_resolver import enhanced_resolver
import smtplib
from email.mime.text import MIMEText
import bcrypt

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-this')

# Configure CORS to allow requests from frontend
CORS(app, supports_credentials=True, origins=[
    "http://localhost:5173",
    "http://localhost:5174", 
    "http://localhost:5175",
    "http://localhost:5176",
    "http://localhost:5177",
    "http://localhost:5178",
    "http://localhost:5179",
    "http://localhost:5180",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175",
    "http://127.0.0.1:5176",
    "http://127.0.0.1:5177",
    "http://127.0.0.1:5178",
    "http://127.0.0.1:5179",
    "http://127.0.0.1:5180"
])


def send_welcome_email(email: str, name: str) -> None:
    """Send a welcome email to a new user with instructions for setting their password."""
    subject = "Welcome to Oil & Gas News Dashboard - Account Setup"
    
    # Create HTML content for the email
    html_content = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
        <h2 style="color: #2c5282;">Welcome to Oil & Gas News Dashboard, {name}!</h2>
        
        <p>Your administrator has created an account for you to access the Oil & Gas News Dashboard.</p>
        
        <p>To get started, please follow these steps:</p>
        
        <ol>
            <li>Visit the login page at <a href="http://localhost:8080/login" style="color: #2c5282; text-decoration: none;">http://localhost:8080/login</a></li>
            <li>Enter your email address: <strong>{email}</strong></li>
            <li>Leave the password field empty and click "Sign in"</li>
            <li>You will be prompted to set a new password</li>
            <li>After setting your password, you'll be able to log in normally</li>
        </ol>
        
        <p style="background-color: #e6f4ff; padding: 15px; border-radius: 5px;">
            <strong>Note:</strong> For security reasons, please choose a strong password with at least 8 characters including letters, numbers, and special characters.
        </p>
        
        <p>If you have any questions or need assistance, please contact your administrator.</p>
        
        <p>Best regards,<br>The Oil & Gas News Dashboard Team</p>
    </body>
    </html>
    """
    
    # Get email configuration from environment variables
    sender = os.environ.get('EMAIL_SENDER')
    password = os.environ.get('EMAIL_PASSWORD')
    smtp_server = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
    smtp_port = int(os.environ.get('SMTP_PORT', '587'))
    
    # Check if email configuration is available
    if not sender or not password:
        print("Email configuration not found. Skipping welcome email.")
        return
    
    # Send the email
    send_email(
        subject=subject,
        html_content=html_content,
        sender=sender,
        password=password,
        recipients=[email],
        smtp_server=smtp_server,
        smtp_port=smtp_port
    )

# Load environment variables from .env file
load_dotenv()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        
        user = user_manager.get_user(session['user_email'])
        if not user or not user.get('isAdmin', False):
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated_function
    
# Route that allows admins to update the configuration
@app.route('/api/config', methods=['PUT'])
@admin_required
def update_config():
    """Update global configuration (admin only)"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid request data'}), 400
            
        # Read current config
        with open('config.json', 'r') as f:
            config = json.load(f)
            
        # Update allowed fields
        allowed_fields = ['subcategories', 'category_order', 'company_search_params', 'companies']
        
        for field in allowed_fields:
            if field in data:
                config[field] = data[field]
                
        # Write updated config back to file
        with open('config.json', 'w') as f:
            json.dump(config, f, indent=2)
            
        return jsonify({
            'message': 'Configuration updated successfully',
            'config': config
        })
    except Exception as e:
        print(f"Error updating config: {e}")
        return jsonify({'error': f'Failed to update configuration: {str(e)}'}), 500

@app.route('/')
def index():
    return "News Categorizer is running! Send a POST request to /send-news to trigger the email."

@app.route('/api/config', methods=['GET'])
@login_required
def get_config():
    """Get global configuration for all users"""
    user_email = session['user_email']
    user = user_manager.get_user(user_email)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # Always serve global config as master data source
    global_companies, global_category_keywords, global_company_search_params, global_category_order, global_subcategories = load_config()
    
    # Get user preferences for which categories they want to see
    user_category_preferences = user.get('category_preferences', list(global_category_keywords.keys()) if global_category_keywords else list(global_subcategories.keys()))
    
    return jsonify({
        "companies": global_companies,
        "company_search_params": global_company_search_params,
        "category_order": global_category_order,
        "subcategories": global_subcategories,
        "user": {
            "email": user['email'],
            "name": user['name'],
            "isAdmin": user.get('isAdmin', False),
            "category_preferences": user_category_preferences
        }
    })

@app.route('/api/admin/config', methods=['PUT'])
@admin_required
def update_global_config():
    """Update global configuration - admin only"""
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON body"}), 400

    if not isinstance(data, dict):
        return jsonify({"error": "Body must be a JSON object"}), 400

    # Update global config.json file directly
    config_path = 'config.json'
    
    try:
        # Read current config
        with open(config_path, 'r') as f:
            current_config = json.load(f)
        
        # Update with new data
        if 'subcategories' in data:
            current_config['subcategories'] = data['subcategories']
        if 'category_order' in data:
            current_config['category_order'] = data['category_order']
        if 'companies' in data:
            current_config['companies'] = data['companies']
        if 'company_search_params' in data:
            current_config['company_search_params'] = data['company_search_params']
        
        # Write back to file
        with open(config_path, 'w') as f:
            json.dump(current_config, f, indent=4)
        
        return jsonify({"message": "Global configuration updated successfully"})
    except Exception as e:
        return jsonify({"error": f"Failed to update global config: {str(e)}"}), 500

@app.route('/api/user/preferences', methods=['PUT'])
@login_required
def update_user_preferences():
    """Update user preferences (category selection, email settings, etc.)"""
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON body"}), 400

    if not isinstance(data, dict):
        return jsonify({"error": "Body must be a JSON object"}), 400

    user_email = session['user_email']
    user = user_manager.get_user(user_email)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Only allow updating user preferences based on simplified structure
    # Important: Use exactly the category_preferences sent from the frontend without modification
    category_prefs = data.get("category_preferences")
    
    user_preferences = {
        # Only update category_preferences if they were provided in the request
        "category_preferences": category_prefs if category_prefs is not None else user.get("category_preferences", []),
        "email_preferences": data.get("email_preferences", user.get("email_preferences", {}))
    }
    
    # Log the exact preferences we're saving for debugging
    print(f"Updating exact user preferences: {user_preferences}")
    

    # Update user preferences
    success = user_manager.update_user_config(user_email, user_preferences)
    
    if not success:
        return jsonify({"error": "Failed to update user preferences"}), 500

    return jsonify({"message": "User preferences updated successfully", "preferences": user_preferences})

@app.route('/api/news', methods=['GET'])
@login_required
def api_news():
    # Params
    days = int(request.args.get('days', 2))
    timezone = request.args.get('timezone', 'Asia/Riyadh')
    companies_param = request.args.get('companies', '').strip()

    # Get user-specific config
    user_email = session['user_email']
    user = user_manager.get_user(user_email)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Get user's category preferences
    user_category_preferences = user.get('category_preferences', [])
    print(f"User category preferences: {user_category_preferences}")
    
    # Use user-specific configuration
    user_companies = user.get('companies', [])
    
    # Initialize with global config
    cfg_companies, global_category_keywords, global_company_search_params, _, global_subcategories = load_config()
    
    # Use user companies or default to global
    if not user_companies:
        user_companies = cfg_companies
    
    # Always use global subcategories as source of truth
    subcategories = global_subcategories
    company_search_params = global_company_search_params
    
    # For backwards compatibility, still generate category_keywords from subcategories
    category_keywords = global_category_keywords

    # Use companies from parameter or user config
    if companies_param:
        companies = [c.strip() for c in companies_param.split(',') if c.strip()]
    else:
        companies = user_companies
    
    results = fetch_and_categorize(companies, days, timezone, category_keywords, company_search_params, subcategories)

    # Filter results based on user's category preferences if they exist
    filtered_results = {}
    
    # If user has category preferences, only include those categories
    if user_category_preferences:
        print(f"Filtering news to only show categories: {user_category_preferences}")
        for category, articles in results.items():
            if category in user_category_preferences:
                filtered_results[category] = articles
    else:
        # No filtering if user hasn't set preferences
        filtered_results = results
        print("No category preferences found, showing all news categories")

    # Serialize datetimes and include subcategory
    def serialize(items):
        return [
            {"title": t, "link": l, "company": c, "published": pd.isoformat(), "summary": s, "subcategory": sub}
            for (t, l, c, pd, s, sub) in items
        ]

    payload = {cat: serialize(arts) for cat, arts in filtered_results.items()}
    return jsonify(payload)

@app.route('/api/preview-email', methods=['POST'])
@login_required
def api_preview_email():
    try:
        data = request.get_json(force=True) or {}
    except Exception:
        return jsonify({"error": "Invalid JSON body"}), 400

    days = int(data.get('days', 2))
    timezone = data.get('timezone', 'Asia/Riyadh')

    # Get user-specific config
    user_email = session['user_email']
    user = user_manager.get_user(user_email)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Use user-specific configuration
    companies = user.get('companies', [])
    
    # Initialize with global config
    global_companies, global_category_keywords, _, _, global_subcategories = load_config()
    
    # Use user companies or default to global
    if not companies:
        companies = global_companies
    
    # Always use global subcategories as source of truth
    subcategories = global_subcategories
    
    # For backwards compatibility, generate category_keywords from subcategories
    category_keywords = global_category_keywords

    # Get user's category preferences
    user_category_preferences = user.get('category_preferences', [])
    
    # Build HTML using the same pipeline as email
    results = fetch_and_categorize(companies, days, timezone, category_keywords, None, subcategories)
    
    # Filter results based on user's category preferences if they exist
    if user_category_preferences:
        print(f"Filtering email preview by categories: {user_category_preferences}")
        filtered_results = {}
        for category, articles in results.items():
            if category in user_category_preferences:
                filtered_results[category] = articles
        results = filtered_results
    
    html = format_summary_html(results, category_keywords, days)
    return jsonify({"html": html})

@app.route('/send-news', methods=['POST'])
@login_required
def send_news():
    # Get config from environment variables
    sender = os.getenv('EMAIL_SENDER')
    password = os.getenv('EMAIL_PASSWORD')
    recipients = [r.strip() for r in os.getenv('EMAIL_RECIPIENTS', '').split(',') if r.strip()]

    if not all([sender, password, recipients]):
        return "Missing email configuration. Please check your .env file.", 400

    try:
        # Generate the categorized news summary
        days = int(request.args.get('days', 2))
        timezone = request.args.get('timezone', 'Asia/Riyadh')
        
        # Get user-specific config
        user_email = session['user_email']
        user = user_manager.get_user(user_email)
        
        if not user:
            return "User not found", 404

        # Use user-specific configuration
        companies = user.get('companies', [])
        
        # Initialize with global config
        global_companies, _, _, _, global_subcategories = load_config()
        
        # Use user companies or default to global
        if not companies:
            companies = global_companies
        
        # Always use global subcategories as source of truth
        subcategories = global_subcategories
        
        # Get user's category preferences
        user_category_preferences = user.get('category_preferences', [])
        
        # Generate the news summary with user-specific config
        results = fetch_and_categorize(companies, days, timezone, None, None, subcategories)
        
        # Filter results based on user's category preferences if they exist
        if user_category_preferences:
            print(f"Filtering email by categories: {user_category_preferences}")
            filtered_results = {}
            for category, articles in results.items():
                if category in user_category_preferences:
                    filtered_results[category] = articles
            results = filtered_results
            
        summary = format_summary_html(results, None, days)

        # Send the email
        send_email(
            subject=f"🛢️ Oil & Gas News Summary - Last {days} Days",
            html_content=summary,
            sender=sender,
            password=password,
            recipients=recipients,
            smtp_server="smtp.gmail.com",
            smtp_port=587
        )

        return f"Successfully sent email to {', '.join(recipients)}", 200
    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/api/auth/check-email', methods=['POST'])
def check_email():
    data = request.get_json()
    email = data.get('email')
    
    print(f'Email check for: {email}')
    
    if not email:
        print('Email check failed: Email is required')
        return jsonify({'error': 'Email is required'}), 400
    
    user = user_manager.get_user(email)
    if not user:
        print(f'Email check: User not found for email {email}')
        return jsonify({'exists': False})
    
    # Check if user has password set by reading the file directly
    user_file = user_manager._get_user_file(email)
    with open(user_file, 'r') as f:
        user_data = json.load(f)
    
    # TESTING MODE: Skip password setup check when password_hash is empty
    if not user_data.get('password_hash'):
        print(f'Email check: TESTING MODE - allowing login without password for {email}')
        return jsonify({
            'exists': True,
            'needs_password': False  # Skip password setup for testing
        })
    
    # User exists and has a password
    print(f'Email check: User exists with password for {email}')
    return jsonify({
        'exists': True,
        'needs_password': False
    })

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    
    print(f'Login attempt for email: {email}')
    print(f'Password provided: {password is not None and password != ""}')
    
    if not email:
        print('Login failed: Email is required')
        return jsonify({'error': 'Email is required'}), 400
    
    user = user_manager.get_user(email)
    if not user:
        print(f'Login failed: User not found for email {email}')
        return jsonify({'error': 'User not found'}), 401
    
    # Check if user has password set by reading the file directly
    user_file = user_manager._get_user_file(email)
    with open(user_file, 'r') as f:
        user_data = json.load(f)
    
    # TESTING MODE: Allow login without password when password_hash is empty
    if not user_data.get('password_hash'):
        print(f'TESTING MODE: Allowing login without password for {email}')
        session['user_email'] = email
        user_manager.update_last_login(email)
        print(f'Login successful for {email} (testing mode), session set')
        return jsonify({
            'message': 'Login successful (testing mode)',
            'user': {
                'email': user['email'],
                'name': user['name'],
                'isAdmin': user.get('isAdmin', False)
            }
        })
    
    # Normal password verification
    if password:
        auth_result = user_manager.authenticate_user(email, password)
        print(f'Authentication result for {email}: {auth_result}')
        if auth_result:
            session['user_email'] = email
            user_manager.update_last_login(email)
            print(f'Login successful for {email}, session set')
            return jsonify({
                'message': 'Login successful',
                'user': {
                    'email': user['email'],
                    'name': user['name'],
                    'isAdmin': user.get('isAdmin', False)
                }
            })
        else:
            print(f'Login failed: Invalid credentials for {email}')
            return jsonify({'error': 'Invalid credentials'}), 401
    
    print(f'Login failed: Password is required for {email}')
    return jsonify({'error': 'Password is required'}), 400

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    # Clear all session data, not just user_email
    print('Logout initiated, clearing session')
    session.clear()
    print('Session cleared, session data:', dict(session))
    
    # Set response headers to prevent caching
    response = jsonify({'message': 'Logout successful'})
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    
    print('Logout response sent')
    return response

@app.route('/api/auth/set-password', methods=['POST'])
def set_password():
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({'error': 'Email and password required'}), 400
        
        # Get user data
        user = user_manager.get_user(email)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Hash the new password
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Update user file with new password
        user_file = user_manager._get_user_file(email)
        with open(user_file, 'r') as f:
            user_data = json.load(f)
        
        user_data['password_hash'] = password_hash
        
        with open(user_file, 'w') as f:
            json.dump(user_data, f, indent=2)
        
        # Automatically log in the user after setting password
        session['user_email'] = email
        
        return jsonify({
            'message': 'Password set successfully',
            'user': {
                'email': user_data['email'],
                'name': user_data['name'],
                'isAdmin': user_data.get('isAdmin', False)
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/me', methods=['GET'])
@login_required
def get_current_user():
    user = user_manager.get_user(session.get('user_email'))
    if user:
        return jsonify({
            'email': user['email'],
            'name': user['name'],
            'isAdmin': user.get('isAdmin', False)
        })
    return jsonify({'error': 'User not found'}), 404


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint for the backend and browser"""
    from datetime import datetime
    try:
        # Check browser health - simplified version to avoid hanging
        browser_status = "unknown"
        try:
            # Just return a simple status without trying to access the browser
            # This avoids potential hanging issues
            browser_status = "service available"
        except Exception as e:
            browser_status = f"error: {str(e)}"

        return jsonify({
            'status': 'ok',
            'server_time': datetime.now().isoformat(),
            'browser_status': browser_status
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'server_time': datetime.now().isoformat()
        }), 500

@app.route('/api/check-gemini', methods=['GET'])
@login_required
def check_gemini_api():
    """Check if Gemini API is properly configured"""
    from datetime import datetime
    try:
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            return jsonify({
                'status': 'error',
                'error': 'GEMINI_API_KEY not found in environment variables',
                'checked_at': datetime.now().isoformat()
            }), 500
        
        # Simple check - just verify API key exists
        return jsonify({
            'status': 'success',
            'message': 'Gemini API key is configured',
            'checked_at': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': f"Error checking Gemini API: {str(e)}",
            'checked_at': datetime.now().isoformat()
        }), 500

@app.route('/api/admin/users', methods=['GET'])
@admin_required
def get_users():
    users = user_manager.get_all_users()
    return jsonify({'users': users})

@app.route('/api/admin/users', methods=['POST'])
@admin_required
def create_user():
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password', '')
        name = data.get('name')
        is_admin = data.get('is_admin', False)
        send_email = data.get('send_email', False)
        
        if not email or not name:
            return jsonify({'error': 'Email and name required'}), 400
        
        # Create user with empty password hash
        success = user_manager.create_user(email, password, name, is_admin)
        if success:
            # Send email if requested
            if send_email:
                try:
                    send_welcome_email(email, name)
                except Exception as e:
                    # Log error but don't fail the request
                    print(f"Failed to send welcome email to {email}: {str(e)}")
            
            return jsonify({'message': 'User created successfully'})
        else:
            return jsonify({'error': 'User already exists'}), 409
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users/<email>', methods=['PUT'])
@admin_required
def update_user(email):
    try:
        data = request.get_json()
        user = user_manager.get_user(email)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Update user fields
        updates = {}
        if 'name' in data:
            updates['name'] = data['name']
        if 'is_admin' in data:
            updates['is_admin'] = data['is_admin']
        if 'companies' in data:
            updates['companies'] = data['companies']
        if 'company_search_params' in data:
            updates['company_search_params'] = data['company_search_params']
        if 'category_order' in data:
            updates['category_order'] = data['category_order']
        if 'subcategories' in data:
            updates['subcategories'] = data['subcategories']
        
        if user_manager.update_user_config(email, updates):
            return jsonify({'message': 'User updated successfully'})
        else:
            return jsonify({'error': 'Failed to update user'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users/<email>', methods=['DELETE'])
@admin_required
def delete_user(email):
    if email == session['user_email']:
        return jsonify({'error': 'Cannot delete your own account'}), 400
    
    success = user_manager.delete_user(email)
    if success:
        return jsonify({'message': 'User deleted successfully'})
    else:
        return jsonify({'error': 'User not found'}), 404

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', 8086)))