import base64
import requests
import json
from typing import Dict, Optional
from utils.config import Config
from utils.logger_utils import setup_logger

logger = setup_logger(__name__)


class SAPAuth:
    def __init__(self):
        self.username = Config.get_sap_username()
        self.password = Config.get_sap_password()
        self.base_url = Config.get_sap_base_url()
        self.session  = requests.Session()
        self.csrf_token: Optional[str] = None

    def _basic_auth(self) -> str:
        return base64.b64encode(f"{self.username}:{self.password}".encode()).decode()

    def _sap_client_header(self) -> Dict[str, str]:
        return {"sap-client": Config.SAP_CLIENT} if Config.SAP_CLIENT else {}

    def get_basic_auth_header(self) -> Dict[str, str]:
        return {
            "Authorization": f"Basic {self._basic_auth()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            **self._sap_client_header(),
        }

    def get_csrf_token_and_cookies(self) -> Optional[str]:
        """Get CSRF token and establish session cookies."""
        try:
            self.session.cookies.clear()
            headers = {
                "Authorization": f"Basic {self._basic_auth()}",
                "x-csrf-token": "fetch",
                "Accept": "application/json",
                **self._sap_client_header(),
            }
            logger.info("Getting CSRF token and establishing session...")
            response = self.session.get(
                f"{self.base_url}{Config.SAP_API_PATH}",
                headers=headers,
                timeout=30,
            )
            logger.info(f"CSRF response status: {response.status_code}")
            logger.info(f"Session cookies after CSRF: {dict(self.session.cookies)}")

            if response.status_code in [200, 404]:
                csrf_token = response.headers.get("x-csrf-token")
                if csrf_token:
                    self.csrf_token = csrf_token
                    logger.info(f"CSRF token obtained: {csrf_token[:10]}...")
                    return csrf_token
                logger.error("CSRF token not found in response headers")
                return None
            logger.error(f"Failed to get CSRF token: {response.status_code} - {response.text}")
            return None
        except Exception as e:
            logger.error(f"Error getting CSRF token: {e}")
            return None

    def make_sap_request(self, url: str, payload: dict) -> requests.Response:
        """Make SAP POST request using established session and CSRF token."""
        if not self.csrf_token:
            raise Exception("CSRF token not available. Call get_csrf_token_and_cookies first.")
        headers = {
            "x-csrf-token": self.csrf_token,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Basic {self._basic_auth()}",
            **self._sap_client_header(),
        }
        logger.info(f"Making SAP request to {url} with {len(self.session.cookies)} session cookies")
        return self.session.post(url, headers=headers, json=payload, timeout=60)
