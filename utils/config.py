import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # SAP S/4HANA — used only as local fallback; BTP uses Destination Service
    SAP_BASE_URL = os.getenv("SAP_BASE_URL", "https://your-tenant.s4hana.cloud.sap")
    SAP_CLIENT   = os.getenv("SAP_CLIENT")
    SAP_USERNAME = os.getenv("SAP_USERNAME")
    SAP_PASSWORD = os.getenv("SAP_PASSWORD")
    SAP_API_PATH = "/sap/opu/odata/sap/API_SALES_ORDER_SRV"

    SAP_SALES_ORG    = os.getenv("SAP_SALES_ORG",    "1010")
    SAP_DIST_CHANNEL = os.getenv("SAP_DIST_CHANNEL", "10")
    SAP_DIVISION     = os.getenv("SAP_DIVISION",     "00")
    SAP_ORDER_TYPE   = os.getenv("SAP_ORDER_TYPE",   "OR")

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL   = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    DEBUG     = os.getenv("DEBUG", "False").lower() == "true"

    # Cache for BTP Destination Service lookup (populated once at first use)
    _dest_cache: dict = {}

    @classmethod
    def _destination(cls) -> dict:
        if not cls._dest_cache:
            from utils.destination_utils import get_sap_from_destination
            cls._dest_cache = get_sap_from_destination("S4HANA_CLOUD") or {}
        return cls._dest_cache

    @classmethod
    def get_sap_base_url(cls) -> str:
        return cls._destination().get("url") or cls.SAP_BASE_URL

    @classmethod
    def get_sap_username(cls) -> str:
        return cls._destination().get("username") or cls.SAP_USERNAME or ""

    @classmethod
    def get_sap_password(cls) -> str:
        return cls._destination().get("password") or cls.SAP_PASSWORD or ""
