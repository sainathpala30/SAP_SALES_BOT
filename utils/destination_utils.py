import os
import json
import requests
from typing import Optional, Dict
from utils.logger_utils import setup_logger

logger = setup_logger(__name__)


def get_sap_from_destination(destination_name: str = "S4HANA_CLOUD") -> Optional[Dict]:
    """
    Fetch SAP connection details from the BTP Destination Service.
    Returns a dict with 'url', 'username', 'password', or None when running locally.
    """
    vcap = os.getenv("VCAP_SERVICES")
    if not vcap:
        return None

    try:
        services = json.loads(vcap)
        dest_instances = services.get("destination", [])
        if not dest_instances:
            logger.warning("No 'destination' service found in VCAP_SERVICES")
            return None

        creds = dest_instances[0].get("credentials", {})
        if not creds:
            logger.warning("Destination service credentials are empty")
            return None

        # Step 1: get OAuth token using client_credentials flow
        token_resp = requests.post(
            f"{creds['url']}/oauth/token",
            data={"grant_type": "client_credentials"},
            auth=(creds["clientid"], creds["clientsecret"]),
            timeout=15,
        )
        token_resp.raise_for_status()
        access_token = token_resp.json()["access_token"]

        # Step 2: fetch the named destination
        dest_resp = requests.get(
            f"{creds['uri']}/destination-configuration/v1/destinations/{destination_name}",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15,
        )
        dest_resp.raise_for_status()
        cfg = dest_resp.json().get("destinationConfiguration", {})

        url = cfg.get("URL", "")
        username = cfg.get("User") or cfg.get("Username", "")
        password = cfg.get("Password", "")

        logger.info(f"Destination '{destination_name}' resolved: {url}")
        return {"url": url, "username": username, "password": password}

    except Exception as e:
        logger.warning(f"Could not fetch destination '{destination_name}': {e}")
        return None
