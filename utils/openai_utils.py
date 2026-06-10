import json
import re
import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from typing import Dict, Any
from utils.config import Config
from utils.logger_utils import setup_logger

logger = setup_logger(__name__)


class OpenAIExtractor:
    """OpenAI-based entity extractor for SAP Sales Order intents."""

    def __init__(self):
        self._llm = None

    @property
    def llm(self):
        if self._llm is None:
            api_key = Config.OPENAI_API_KEY
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable is not set.")
            os.environ["OPENAI_API_KEY"] = api_key
            self._llm = ChatOpenAI(model_name=Config.OPENAI_MODEL, max_tokens=1024)
        return self._llm

    def extract_sales_order_details(self, user_query: str) -> Dict[str, Any]:
        """Extract sales order details from user query using OpenAI."""
        try:
            prompt_template = ChatPromptTemplate.from_template("""
Extract sales order information from this user message and return ONLY a JSON response.

User message: "{user_query}"

Return JSON in this exact format:
{{
  "intent": "create_sales_order" | "check_order_status" | "get_price" | "unknown",
  "entities": {{
    "customer_id": "extracted customer ID or null",
    "material_code": "extracted material code or null",
    "quantity": extracted_quantity_number_or_null,
    "unit": "PC" | "KG" | "L" | null,
    "order_id": "extracted order ID or null",
    "delivery_date": "YYYY-MM-DD or null"
  }}
}}

Examples:
- "Create order for customer CUST001, material MAT123, quantity 10" -> intent: "create_sales_order"
- "If quantity is not passed, default to 1 and unit to PC"
- "Check status of order SO12345" -> intent: "check_order_status"
- "What is price of material MAT456?" -> intent: "get_price"
""")
            chain = prompt_template | self.llm
            result = chain.invoke({"user_query": user_query})
            text = result.content
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                parsed = json.loads(match.group())
                parsed["confidence"] = 0.8 if parsed.get("intent", "unknown") != "unknown" else 0.1
                return parsed
            return self._fallback_response()
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}")
            return self._fallback_response()
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return self._fallback_response()

    def order_status_human_readable(self, order_data: dict) -> str:
        """Generate a professional email-style order status response."""
        delivery_status_map = {
            "A": "Not yet delivered",
            "B": "Partially delivered",
            "C": "Completely delivered",
        }
        delivery_status = order_data.get("OverallTotalDeliveryStatus", "Unknown")
        delivery_status_text = delivery_status_map.get(delivery_status, "Status unknown")
        customer_number = order_data.get("SoldToParty", "Valued Customer")
        order_number = order_data.get("SalesOrder", "N/A")
        total_amount = order_data.get("TotalNetAmount", "N/A")
        currency = order_data.get("TransactionCurrency", "")

        prompt_template = ChatPromptTemplate.from_template("""
Write a professional email to a customer about their sales order status.
Use ONLY the following actual data values — do not use placeholders or variable names:

Customer Number : {customer_number}
Order Number    : {order_number}
Delivery Status : {delivery_status_code} ({delivery_status_text})
Total Value     : {total_amount} {currency}

The email must follow this structure exactly:

Dear [Customer Number],

Thanks for reaching out to us for getting the order status for your order [Order Number].

The current delivery status of the order is [Delivery Status Code] ([Delivery Status Description]).

The total order value is [Total Value].

Thanks,
Coforge
https://www.coforge.com
""")
        chain = prompt_template | self.llm
        response = chain.invoke({
            "customer_number": customer_number,
            "order_number": order_number,
            "delivery_status_code": delivery_status,
            "delivery_status_text": delivery_status_text,
            "total_amount": total_amount,
            "currency": currency,
        })
        return response.content

    def _fallback_response(self) -> Dict[str, Any]:
        return {
            "intent": "unknown",
            "confidence": 0.1,
            "entities": {
                "customer_id": None,
                "material_code": None,
                "quantity": None,
                "unit": None,
                "order_id": None,
                "delivery_date": None,
            },
        }
