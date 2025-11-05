from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import List, Optional, Dict, Any
from enum import Enum

class AppointmentType(str, Enum):
    consultation = "consultation"
    followup = "followup"
    physical = "physical"
    specialist = "specialist"

class TimeSlot(BaseModel):
    start_time: str = Field(..., description="Start time in HH:MM format")
    end_time: str = Field(..., description="End time in HH:MM format")
    available: bool = Field(..., description="Whether the slot is available")

class AvailabilityRequest(BaseModel):
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    appointment_type: AppointmentType = Field(..., description="Type of appointment")

class AvailabilityResponse(BaseModel):
    date: str
    appointment_type: AppointmentType  # Changed from str to AppointmentType
    available_slots: List[TimeSlot]

class PatientInfo(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: str = Field(..., pattern=r'^\+?1?-?\d{3}-?\d{3}-?\d{4}$')

class BookingRequest(BaseModel):
    appointment_type: AppointmentType
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    start_time: str = Field(..., description="Start time in HH:MM format")
    patient: PatientInfo
    reason: str = Field(..., min_length=1, max_length=500)

class BookingResponse(BaseModel):
    booking_id: str
    status: str
    confirmation_code: str
    details: Dict[str, Any]  # Changed from dict to Dict[str, Any]

class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None  # Changed from message/code to detail

class FAQRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500, description="User's question about the clinic")
    context: Optional[str] = Field(default=None, description="Previous conversation context")

class FAQResponse(BaseModel):
    answer: str = Field(..., description="AI-generated answer based on clinic information")
    sources: List[str] = Field(..., description="Relevant clinic information sources used")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score of the answer")
    context_id: str = Field(..., description="Context ID for follow-up questions")