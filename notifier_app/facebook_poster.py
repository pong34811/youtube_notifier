"""
Facebook poster for posting messages to a Facebook Page.
Reads credentials from the GlobalSettings model.
"""

import logging
import requests

logger = logging.getLogger(__name__)


class FacebookPoster:
    """Posts messages to a Facebook Page via the Graph API."""

    def __init__(self, settings_obj):
        self.page_id = settings_obj.facebook_page_id
        self.access_token = settings_obj.facebook_access_token
        self.api_version = settings_obj.facebook_api_version
        self.base_url = f"https://graph.facebook.com/{self.api_version}"
        self.last_post_id = ""

    def post(self, message: str, image_url: str = None) -> bool:
        """Post a message to the Facebook Page. Returns True if successful."""
        if not self.page_id or not self.access_token:
            logger.error("Facebook page_id or access_token not configured")
            return False

        if image_url:
            return self._post_with_image(message, image_url)
        return self._post_text_only(message)

    def _post_text_only(self, message: str) -> bool:
        """Post text only to Facebook."""
        url = f"{self.base_url}/{self.page_id}/feed"
        payload = {
            'message': message,
            'access_token': self.access_token
        }

        try:
            response = requests.post(url, data=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            if 'id' in result:
                self.last_post_id = result['id']
                logger.info(f"Posted to Facebook: {result['id']}")
                return True
            else:
                logger.error(f"Facebook post failed: {result}")
                return False
        except requests.exceptions.RequestException as e:
            logger.error(f"Error posting to Facebook: {e}")
            return False

    def _post_with_image(self, message: str, image_url: str) -> bool:
        """Post with image to Facebook by uploading photo with message."""
        url = f"{self.base_url}/{self.page_id}/photos"
        payload = {
            'url': image_url,
            'message': message,
            'access_token': self.access_token
        }

        try:
            response = requests.post(url, data=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            if 'post_id' in result:
                self.last_post_id = result['post_id']
                logger.info(f"Posted to Facebook with image: {result['post_id']}")
                return True
            elif 'id' in result:
                self.last_post_id = result['id']
                logger.info(f"Posted to Facebook with image: {result['id']}")
                return True
            else:
                logger.error(f"Facebook post with image failed: {result}")
                return False
        except requests.exceptions.RequestException as e:
            logger.error(f"Error posting to Facebook with image: {e}")
            return False