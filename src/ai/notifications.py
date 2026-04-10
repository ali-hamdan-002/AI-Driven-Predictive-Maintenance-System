# notifications.py
import logging
from fcm_django.models import FCMDevice
from firebase_admin import messaging

logger = logging.getLogger(__name__)

def send_notification(user, title, body, data=None):
    """
    Send an FCM notification to a specific user
    """
    try:
        devices = FCMDevice.objects.filter(user=user, active=True)
        if not devices.exists():
            logger.info(f"No active devices found for user {user.id}")
            return False
        
        # Create message
        message = messaging.Message(
            notification=messaging.Notification(
                title=title,
                body=body,
            ),
            data=data or {},
        )
        
        # Send to all devices of the user
        response = devices.send_message(message)
        logger.info(f"Sent notification to user {user.id}: {title}")
        logger.debug(f"Notification details: {body}, Response: {response}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send notification to user {user.id}: {str(e)}")
        return False

def send_notification_to_role(role, title, body, data=None):
    """
    Send an FCM notification to all users with a specific role
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    try:
        users = User.objects.filter(role=role)
        success_count = 0
        
        for user in users:
            if send_notification(user, title, body, data):
                success_count += 1
        
        logger.info(f"Sent notification to {success_count}/{len(users)} users with role {role}")
        return success_count > 0
        
    except Exception as e:
        logger.error(f"Failed to send notification to role {role}: {str(e)}")
        return False