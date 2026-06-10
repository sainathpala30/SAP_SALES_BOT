import os
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from reuse.chatbot_service import ChatbotService
from model.entities import ChatbotResponse
from utils.logger_utils import setup_logger

logger = setup_logger(__name__)

app = FastAPI(
    title="Coforge S/4HANA Sales Order Chatbot",
    description="NLP-powered chatbot for SAP Sales Order operations",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_chatbot: ChatbotService = None


def get_chatbot() -> ChatbotService:
    global _chatbot
    if _chatbot is None:
        _chatbot = ChatbotService()
    return _chatbot


class MessageRequest(BaseModel):
    message: str


class MessageResponse(BaseModel):
    response: str
    success: bool
    data: dict
    error: str


@app.post("/chat", response_model=MessageResponse)
async def chat_endpoint(request: MessageRequest):
    """Main chat endpoint."""
    try:
        logger.info(f"Received message: {request.message}")
        result = get_chatbot().process_message(request.message)
        return MessageResponse(
            response=result.message or "",
            success=result.success,
            data=result.data or {},
            error=result.error or "",
        )
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "SAP Sales Order Chatbot"}


# Serve the Fiori UI5 webapp as static files.
# API routes defined above take priority over the static mount.
_webapp_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fioriapp", "webapp")
if os.path.isdir(_webapp_dir):
    app.mount("/", StaticFiles(directory=_webapp_dir, html=True), name="webapp")
    logger.info(f"Serving Fiori webapp from {_webapp_dir}")


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    logger.info(f"Starting SAP Sales Order Chatbot on port {port}...")
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
