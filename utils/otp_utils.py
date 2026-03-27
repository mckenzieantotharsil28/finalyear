import os
import random
from flask_mail import Message

def generate_otp():
    """Generates a 6-digit random OTP."""
    return str(random.randint(100000, 999999))

def send_email_otp(mail, email, otp):
    """Prints Email OTP clearly to console."""
    print("*" * 50)
    print(f"📧 EMAIL OTP GENERATED FOR: {email}")
    print(f"👉 YOUR EMAIL OTP IS: {otp} 👈")
    print("*" * 50)
    return True

def send_sms_otp(phone, otp):
    """Prints SMS OTP clearly to console."""
    print("*" * 50)
    print(f"📱 MOBILE OTP GENERATED FOR: {phone}")
    print(f"👉 YOUR SMS OTP IS: {otp} 👈")
    print("*" * 50)
    return True
