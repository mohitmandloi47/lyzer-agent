from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from api.calendly_integration import CalendlyService
from rag.faq_rag import FAQRAGSystem
from models.schemas import (
    AvailabilityRequest, AvailabilityResponse, BookingRequest, 
    BookingResponse, ErrorResponse, AppointmentType, FAQRequest, FAQResponse
)

app = FastAPI(
    title="Medical Appointment Scheduling & FAQ API",
    description="Mock Calendly integration + LangChain RAG-based FAQ system for medical clinic",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

calendly_service = CalendlyService()
faq_system = FAQRAGSystem()

@app.get("/", tags=["Health Check"])
async def root():
    return {
        "message": "Medical Appointment Scheduling & FAQ API",
        "status": "active",
        "version": "2.0.0",
        "features": ["Scheduling", "RAG FAQ", "LangChain", "Pinecone"],
        "endpoints": {
            "availability": "/api/calendly/availability",
            "booking": "/api/calendly/book",
            "faq": "/api/ask-faq",
            "faq_with_context": "/api/ask-faq-context"
        }
    }


@app.get("/api/calendly/availability", 
         response_model=AvailabilityResponse,
         tags=["Scheduling"])
async def get_availability(
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    appointment_type: AppointmentType = Query(..., description="Type of appointment")
):
    """
    Get available time slots for a specific date and appointment type.
    
    - **date**: Date in YYYY-MM-DD format
    - **appointment_type**: consultation, followup, physical, or specialist
    """
    try:
        request = AvailabilityRequest(date=date, appointment_type=appointment_type)
        return calendly_service.get_availability(request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.post("/api/calendly/book", 
          response_model=BookingResponse,
          tags=["Scheduling"])
async def book_appointment(request: BookingRequest):
    """
    Book an appointment with patient information.
    
    Required fields:
    - **appointment_type**: consultation, followup, physical, or specialist
    - **date**: Date in YYYY-MM-DD format
    - **start_time**: Start time in HH:MM format
    - **patient**: Patient information (name, email, phone)
    - **reason**: Reason for visit
    """
    try:
        return calendly_service.book_appointment(request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/api/calendly/appointments/{date}", tags=["Scheduling"])
async def get_appointments_by_date(date: str):
    """Get all appointments for a specific date (for testing purposes)"""
    try:
        appointments = calendly_service._get_existing_appointments(date)
        return {
            "date": date,
            "appointments": appointments,
            "count": len(appointments)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving appointments: {str(e)}")

@app.post("/api/ask-faq", 
          response_model=FAQResponse,
          tags=["FAQ"])
async def ask_faq(request: FAQRequest):
    """
    Ask questions about the clinic using LangChain RAG system.
    
    - **question**: Your question about the clinic
    - **context**: Not used in this endpoint (use /api/ask-faq-context for context)
    """
    try:
        result = faq_system.ask_question(request.question, use_context=False)
        
        return FAQResponse(
            answer=result["answer"],
            sources=result["sources"],
            confidence=result["confidence"],
            context_id=result["context_id"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing FAQ: {str(e)}")

@app.post("/api/ask-faq-context", 
          response_model=FAQResponse,
          tags=["FAQ"])
async def ask_faq_with_context(request: FAQRequest):
    """
    Ask questions with conversation context using LangChain memory.
    
    - **question**: Your question about the clinic
    - **context**: Previous context managed automatically by LangChain.
    """
    try:
        result = faq_system.ask_with_context(request.question)
        
        return FAQResponse(
            answer=result["answer"],
            sources=result["sources"],
            confidence=result["confidence"],
            context_id=result["context_id"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing FAQ with context: {str(e)}")

@app.post("/api/faq/clear-context", tags=["FAQ"])
async def clear_faq_context():
    """Clear conversation context"""
    try:
        faq_system.clear_context()
        return {"message": "Context cleared successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing context: {str(e)}")


@app.get("/api/faq/similar/{question}", tags=["FAQ"])
async def get_similar_documents(question: str, k: int = 3):
    """Get similar documents for debugging (shows what the retriever finds)"""
    try:
        docs = faq_system.get_similar_documents(question, k)
        return {
            "question": question,
            "similar_documents": docs,
            "count": len(docs)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving documents: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)