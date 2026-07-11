import re

def clean_and_validate_phone(phone_str):
    """
    Cleans and formats an Indian mobile number.
    Returns the cleaned number in the format +91XXXXXXXXXX or None if invalid.
    
    Handles cases where users:
    - Miss +91 (e.g. 9876543210 -> +919876543210)
    - Use 91 without plus (e.g. 919876543210 -> +919876543210)
    - Use 0 (e.g. 09876543210 -> +919876543210)
    - Include spaces, dashes, or brackets
    """
    if not phone_str:
        return None
        
    cleaned = re.sub(r'[^\d+]', '', phone_str)
    digits = cleaned.lstrip('+')
    
    if len(digits) == 10:
        return f"+91{digits}"
    if len(digits) == 11 and digits.startswith('0'):
        return f"+91{digits[1:]}"
    if len(digits) == 12 and digits.startswith('91'):
        return f"+{digits}"
        
    if 10 <= len(digits) <= 15:
        return cleaned if cleaned.startswith('+') else f"+{cleaned}"
            
    return None

from datetime import datetime, timezone, timedelta

def get_ist_now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None)

def get_ist_today():
    return get_ist_now().date()
