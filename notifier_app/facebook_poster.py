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
        self.last_error = ""

    def post(self, message: str, image_url: str = None) -> bool:
        """Post a message to the Facebook Page. Returns True if successful."""
        if not self.page_id or not self.access_token:
            logger.error("Facebook page_id or access_token not configured")
            return False

        if image_url:
            success = self._post_with_image(message, image_url)
            if success:
                return True
            # Fallback to text-only if image posting fails
            logger.warning("Image post failed, falling back to text-only post")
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
                self.last_error = ""
                logger.info(f"Posted to Facebook: {result['id']}")
                return True
            else:
                self.last_error = str(result)
                logger.error(f"Facebook post failed: {result}")
                return False
        except requests.exceptions.RequestException as e:
            self.last_error = str(e)
            logger.error(f"Error posting to Facebook: {e}")
            return False

    def _download_image(self, image_url: str) -> bytes | None:
        """Download image from URL and return bytes."""
        try:
            response = requests.get(image_url, timeout=15)
            response.raise_for_status()
            content_type = response.headers.get('Content-Type', '')
            if 'image' not in content_type and len(response.content) < 1000:
                logger.error(f"Downloaded content is not an image: {content_type}")
                return None
            return response.content
        except requests.exceptions.RequestException as e:
            logger.error(f"Error downloading image from {image_url}: {e}")
            return None

    def _post_with_image(self, message: str, image_url: str) -> bool:
        """Post with image to Facebook by downloading then uploading the photo."""
        # Step 1: Download image from source
        image_data = self._download_image(image_url)
        if not image_data:
            self.last_error = f"Failed to download image from {image_url}"
            logger.warning(self.last_error)
            return False

        # Step 2: Upload to Facebook using multipart form
        url = f"{self.base_url}/{self.page_id}/photos"
        files = {
            'source': ('thumbnail.jpg', image_data, 'image/jpeg')
        }
        payload = {
            'message': message,
            'access_token': self.access_token
        }

        try:
            response = requests.post(url, data=payload, files=files, timeout=30)
            result = response.json()

            if response.status_code != 200:
                error_msg = result.get('error', {}).get('message', 'Unknown error')
                self.last_error = f"FB error ({response.status_code}): {error_msg}"
                logger.error(self.last_error)
                return False

            if 'post_id' in result:
                self.last_post_id = result['post_id']
                self.last_error = ""
                logger.info(f"Posted to Facebook with image: {result['post_id']}")
                return True
            elif 'id' in result:
                self.last_post_id = result['id']
                self.last_error = ""
                logger.info(f"Posted to Facebook with image: {result['id']}")
                return True
            else:
                self.last_error = str(result)
                logger.error(f"Facebook post with image failed: {result}")
                return False
        except requests.exceptions.RequestException as e:
            self.last_error = str(e)
            logger.error(f"Error posting to Facebook with image: {e}")
            return False