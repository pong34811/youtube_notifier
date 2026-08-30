"""
Facebook poster for posting messages to a Facebook Page.
Reads credentials from the GlobalSettings model.
Supports automatic token refresh when user access token is configured.
"""

import logging
from datetime import datetime, timezone, timedelta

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
        # Token refresh fields
        self.app_id = settings_obj.facebook_app_id
        self.app_secret = settings_obj.facebook_app_secret
        self.user_access_token = settings_obj.facebook_user_access_token

    def post(self, message: str, image_url: str = None) -> bool:
        """Post a message to the Facebook Page. Returns True if successful."""
        if not self.page_id or not self.access_token:
            logger.error("Facebook page_id or access_token not configured")
            self.last_error = "Facebook page_id or access_token not configured"
            return False

        if image_url:
            success = self._post_with_image(message, image_url)
            if success:
                return True
            logger.warning("Image post failed, falling back to text-only post")
        return self._post_text_only(message)

    def _post_text_only(self, message: str) -> bool:
        """Post text only to Facebook."""
        url = f"{self.base_url}/{self.page_id}/feed"
        payload = {
            "message": message,
            "access_token": self.access_token,
        }

        try:
            response = requests.post(url, data=payload, timeout=30)
            result = response.json()

            if response.status_code != 200:
                error_data = result.get("error", {})
                error_msg = error_data.get("message", str(result))
                error_code = error_data.get("code", "unknown")
                self.last_error = f"FB error {error_code}: {error_msg}"
                logger.error(f"Facebook post failed: {self.last_error}")
                if error_code == 190:
                    self.last_error += "\n\u2192 Please update your Facebook Access Token in Global Settings."
                return False

            if "id" in result:
                self.last_post_id = result["id"]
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
            content_type = response.headers.get("Content-Type", "")
            if "image" not in content_type and len(response.content) < 1000:
                logger.error(f"Downloaded content is not an image: {content_type}")
                return None
            return response.content
        except requests.exceptions.RequestException as e:
            logger.error(f"Error downloading image from {image_url}: {e}")
            return None

    def _post_with_image(self, message: str, image_url: str) -> bool:
        """Post with image to Facebook by downloading then uploading the photo."""
        image_data = self._download_image(image_url)
        if not image_data:
            self.last_error = f"Failed to download image from {image_url}"
            logger.warning(self.last_error)
            return False

        url = f"{self.base_url}/{self.page_id}/photos"
        files = {
            "source": ("thumbnail.jpg", image_data, "image/jpeg"),
        }
        payload = {
            "message": message,
            "access_token": self.access_token,
        }

        try:
            response = requests.post(url, data=payload, files=files, timeout=30)
            result = response.json()

            if response.status_code != 200:
                error_data = result.get("error", {})
                error_msg = error_data.get("message", "Unknown error")
                error_code = error_data.get("code", "unknown")
                self.last_error = f"FB error {error_code}: {error_msg}"
                logger.error(self.last_error)
                if error_code == 190:
                    self.last_error += "\n\u2192 Please update your Facebook Access Token in Global Settings."
                return False

            if "post_id" in result:
                self.last_post_id = result["post_id"]
                self.last_error = ""
                logger.info(f"Posted to Facebook with image: {result['post_id']}")
                return True
            elif "id" in result:
                self.last_post_id = result["id"]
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

    # ===== Token Auto-Refresh Methods =====

    def get_app_access_token(self) -> str | None:
        """Get app access token from app_id and app_secret."""
        if not self.app_id or not self.app_secret:
            logger.debug("Facebook app_id or app_secret not configured")
            return None

        url = f"{self.base_url}/oauth/access_token"
        params = {
            "client_id": self.app_id,
            "client_secret": self.app_secret,
            "grant_type": "client_credentials",
        }

        try:
            response = requests.get(url, params=params, timeout=15)
            result = response.json()
            if "access_token" in result:
                return result["access_token"]
            else:
                logger.error(f"Failed to get app access token: {result}")
                return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Error getting app access token: {e}")
            return None

    def debug_token(self, token: str) -> dict | None:
        """Check token validity and expiry using debug_token endpoint."""
        app_token = self.get_app_access_token()
        if not app_token:
            logger.warning("Cannot debug token: app access token not available")
            return None

        url = f"{self.base_url}/debug_token"
        params = {
            "input_token": token,
            "access_token": app_token,
        }

        try:
            response = requests.get(url, params=params, timeout=15)
            result = response.json()
            if "data" in result:
                return result["data"]
            else:
                logger.error(f"Debug token failed: {result}")
                return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Error debugging token: {e}")
            return None

    def check_token_expiry(self) -> dict:
        """Check if the current page token is expired or about to expire."""
        result = {
            "is_valid": False,
            "expires_at": None,
            "days_remaining": None,
            "needs_refresh": True,
            "error": None,
            "user_token_configured": bool(self.user_access_token),
        }

        if not self.access_token:
            result["error"] = "No access token configured"
            return result

        token_info = self.debug_token(self.access_token)
        if not token_info:
            result["error"] = "Could not debug token (check app_id/app_secret)"
            result["needs_refresh"] = False
            return result

        result["is_valid"] = token_info.get("is_valid", False)

        expires_at_ts = token_info.get("expires_at", 0)
        if expires_at_ts and expires_at_ts > 0:
            result["expires_at"] = datetime.fromtimestamp(expires_at_ts, tz=timezone.utc)
            now = datetime.now(timezone.utc)
            delta = result["expires_at"] - now
            result["days_remaining"] = delta.days
            result["needs_refresh"] = result["days_remaining"] < 7
        else:
            # expires_at = 0 means token never expires
            result["expires_at"] = None
            result["days_remaining"] = None
            result["needs_refresh"] = False

        if not result["is_valid"]:
            result["needs_refresh"] = True
            result["error"] = "Token is invalid/expired"

        return result

    def get_user_id(self) -> str | None:
        """Get the user ID for the current user access token."""
        if not self.user_access_token:
            logger.debug("No user access token configured")
            return None

        url = f"{self.base_url}/me"
        params = {
            "fields": "id,name",
            "access_token": self.user_access_token,
        }

        try:
            response = requests.get(url, params=params, timeout=15)
            result = response.json()
            if "id" in result:
                return result["id"]
            else:
                logger.error(f"Failed to get user ID: {result}")
                return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Error getting user ID: {e}")
            return None

    def refresh_page_token(self, settings_obj=None) -> bool:
        """Refresh the page access token using the long-lived user access token."""
        if not self.user_access_token:
            logger.warning("Cannot refresh page token: no user access token configured")
            self.last_error = "No user access token configured for auto-refresh"
            return False

        # Get user ID
        user_id = self.get_user_id()
        if not user_id:
            self.last_error = "Failed to get user ID from user access token"
            logger.error(self.last_error)
            return False

        # Get page access token directly (v26.0+ doesn't support /me/accounts without pages_show_list)
        url = f"{self.base_url}/{self.page_id}"
        params = {
            "access_token": self.user_access_token,
            "fields": "id,name,access_token",
        }

        try:
            response = requests.get(url, params=params, timeout=15)
            result = response.json()

            if "error" in result:
                error_msg = result.get("error", {}).get("message", str(result))
                self.last_error = f"Failed to get page token: {error_msg}"
                logger.error(self.last_error)
                return False

            if "access_token" not in result:
                self.last_error = "Page found but no access_token returned"
                logger.error(self.last_error)
                return False

            new_token = result["access_token"]
            self.access_token = new_token
            self.last_error = ""
            logger.info(f"Successfully refreshed page token for page {self.page_id}")

            # Update settings in database if provided
            if settings_obj:
                settings_obj.facebook_access_token = new_token
                settings_obj.facebook_token_expires_at = (
                    datetime.now(timezone.utc) + timedelta(days=60)
                )
                settings_obj.save(
                    update_fields=["facebook_access_token", "facebook_token_expires_at"]
                )

            return True

        except requests.exceptions.RequestException as e:
            self.last_error = f"Error refreshing page token: {e}"
            logger.error(self.last_error)
            return False

    def _extend_user_token(self) -> str | None:
        """Exchange a short-lived user token for a long-lived one (60 days)."""
        if not self.user_access_token or not self.app_id or not self.app_secret:
            return None

        url = f"{self.base_url}/oauth/access_token"
        params = {
            "grant_type": "fb_exchange_token",
            "client_id": self.app_id,
            "client_secret": self.app_secret,
            "fb_exchange_token": self.user_access_token,
        }

        try:
            response = requests.get(url, params=params, timeout=15)
            result = response.json()
            if "access_token" in result:
                return result["access_token"]
            logger.error(f"Failed to extend token: {result}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Error extending token: {e}")
            return None

    def ensure_valid_token(self, settings_obj=None) -> bool:
        """Check if token is valid, refresh if needed."""
        status = self.check_token_expiry()

        if status["is_valid"] and not status["needs_refresh"]:
            logger.debug(f"Token is valid, {status['days_remaining']} days remaining")
            return True

        # Token needs refresh
        if not self.user_access_token:
            logger.warning("Token expired but no user access token for auto-refresh")
            self.last_error = (
                f"Token expired! {status.get('error', '')}\n"
                "\u2192 Configure a User Access Token in Global Settings for auto-refresh,\n"
                "  or manually update the Page Access Token."
            )
            return False

        logger.info("Token expired or about to expire, attempting auto-refresh...")
        return self.refresh_page_token(settings_obj)
