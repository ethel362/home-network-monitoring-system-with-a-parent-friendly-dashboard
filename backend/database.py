import sqlite3
import hashlib
from datetime import datetime
import json

class Database:
    def __init__(self, db_path='users.db'):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                security_question TEXT,
                security_answer TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # Password reset tokens table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reset_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                token TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                used BOOLEAN DEFAULT 0,
                FOREIGN KEY (email) REFERENCES users(email)
            )
        ''')
        
        # User activity log table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                action TEXT NOT NULL,
                ip_address TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                details TEXT,
                FOREIGN KEY (email) REFERENCES users(email)
            )
        ''')
        
        # Create admin user if not exists
        cursor.execute("SELECT * FROM users WHERE email = 'admin@example.com'")
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO users (username, email, password, role)
                VALUES (?, ?, ?, ?)
            ''', ('Administrator', 'admin@example.com', 
                  hashlib.sha256('Admin123!'.encode()).hexdigest(), 'admin'))
        
        conn.commit()
        conn.close()
    
    def create_user(self, username, email, password, role='user'):
        """Create a new user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO users (username, email, password, role)
                VALUES (?, ?, ?, ?)
            ''', (username, email, password, role))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()
    
    def get_user(self, email):
        """Get user by email"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        conn.close()
        return dict(user) if user else None
    
    def authenticate_user(self, email, password):
        """Authenticate user credentials"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM users 
            WHERE email = ? AND password = ? AND is_active = 1
        ''', (email, password))
        user = cursor.fetchone()
        
        if user:
            # Update last login
            cursor.execute('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP
                WHERE email = ?
            ''', (email,))
            conn.commit()
        
        conn.close()
        return dict(user) if user else None
    
    def update_password(self, email, new_password):
        """Update user password"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE users SET password = ? WHERE email = ?
        ''', (new_password, email))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    def update_security_question(self, email, question, answer):
        """Update security question"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE users 
            SET security_question = ?, security_answer = ?
            WHERE email = ?
        ''', (question, answer, email))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    def update_profile(self, email, username):
        """Update user profile"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE users SET username = ? WHERE email = ?
        ''', (username, email))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    def save_reset_token(self, email, token, expires_at):
        """Save password reset token"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Delete old tokens for this email
        cursor.execute('DELETE FROM reset_tokens WHERE email = ?', (email,))
        
        # Insert new token
        cursor.execute('''
            INSERT INTO reset_tokens (email, token, expires_at)
            VALUES (?, ?, ?)
        ''', (email, token, expires_at.isoformat()))
        
        conn.commit()
        conn.close()
    
    def get_reset_token(self, token):
        """Get reset token details"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM reset_tokens 
            WHERE token = ? AND used = 0
        ''', (token,))
        result = cursor.fetchone()
        conn.close()
        return dict(result) if result else None
    
    def delete_reset_token(self, token):
        """Delete used reset token"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE reset_tokens SET used = 1 WHERE token = ?', (token,))
        conn.commit()
        conn.close()
    
    def log_activity(self, email, action, ip_address=None, details=None):
        """Log user activity"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO user_activities (email, action, ip_address, details)
            VALUES (?, ?, ?, ?)
        ''', (email, action, ip_address, details))
        conn.commit()
        conn.close()
    
    def get_user_activities(self, email, limit=50):
        """Get user activity log"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM user_activities 
            WHERE email = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (email, limit))
        activities = cursor.fetchall()
        conn.close()
        return [dict(activity) for activity in activities]
    
    def get_all_users(self):
        """Get all users (admin function)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, email, role, created_at, last_login, is_active FROM users')
        users = cursor.fetchall()
        conn.close()
        return [dict(user) for user in users]
    
    def delete_user(self, email):
        """Delete user (admin function)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM users WHERE email = ?', (email,))
        cursor.execute('DELETE FROM user_activities WHERE email = ?', (email,))
        cursor.execute('DELETE FROM reset_tokens WHERE email = ?', (email,))
        conn.commit()
        conn.close()

# Import hashlib for password hashing in admin creation
import hashlib