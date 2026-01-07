"""
Sample Python file for testing the code review agent.
This file intentionally contains some issues for the reviewer to find.
"""

import os
import sys
import json

# TODO: Add proper configuration management
CONFIG = {"debug": True, "max_retries": 3}


def process_user_data(user_id, name, email, age, status, metadata=None):
    """Process user data and save to database.
    
    This function has too many parameters and could be refactored.
    """
    # Magic number - should be a constant
    if age < 18:
        raise ValueError("User must be at least 18 years old")
    
    if age > 120:
        raise ValueError("Invalid age")
    
    # Potential SQL injection vulnerability (for demo purposes)
    query = f"INSERT INTO users (id, name, email) VALUES ({user_id}, '{name}', '{email}')"
    
    # Long function with multiple responsibilities
    validated_email = None
    if "@" in email and "." in email:
        validated_email = email.lower().strip()
    else:
        print("Invalid email format")  # Should use logging
        return None
    
    result = {
        "user_id": user_id,
        "name": name,
        "email": validated_email,
        "age": age,
        "status": status,
        "metadata": metadata or {},
        "created": True,
    }
    
    # Debug print statement
    print(f"Created user: {result}")
    
    return result


def calculate_discount(price, discount_percent, is_member, has_coupon, coupon_value=0):
    """Calculate the final price after discounts."""
    
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("Invalid discount")
    
    # Complex nested logic
    if is_member:
        if has_coupon:
            if coupon_value > 50:
                final_price = price * (1 - discount_percent/100) - coupon_value - 10
            else:
                final_price = price * (1 - discount_percent/100) - coupon_value
        else:
            final_price = price * (1 - discount_percent/100) - 5
    else:
        if has_coupon:
            final_price = price * (1 - discount_percent/100) - coupon_value
        else:
            final_price = price * (1 - discount_percent/100)
    
    return max(0, final_price)


def fetch_data(url):
    """Fetch data from URL."""
    try:
        # Bare except clause - bad practice
        import requests
        response = requests.get(url)
        return response.json()
    except:
        return None


class UserManager:
    """Manages user operations."""
    
    def __init__(self):
        self.users = {}
        self.count = 0
    
    def add_user(self, user_data):
        """Add a new user."""
        self.count += 1
        user_id = self.count
        self.users[user_id] = user_data
        return user_id
    
    def get_user(self, user_id):
        """Get user by ID."""
        if user_id in self.users:
            return self.users[user_id]
        return None
    
    def delete_user(self, user_id):
        """Delete a user."""
        if user_id in self.users:
            del self.users[user_id]
            return True
        return False


# Global state - could be problematic
_manager = UserManager()


def get_manager():
    """Get the global user manager instance."""
    return _manager

