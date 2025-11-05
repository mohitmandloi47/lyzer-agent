import json
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any
from fastapi import HTTPException
from models.schemas import (
    AvailabilityRequest, AvailabilityResponse, BookingRequest, 
    BookingResponse, TimeSlot, AppointmentType
)

class CalendlyService:
    def __init__(self):
        self.data_file = "data/doctor_schedule.json"
        self.schedule_data = self._load_schedule_data()
    
    def _load_schedule_data(self) -> Dict[str, Any]:
        try:
            with open(self.data_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            raise HTTPException(status_code=500, detail="Schedule data not found")
    
    def _save_schedule_data(self):
        with open(self.data_file, 'w') as f:
            json.dump(self.schedule_data, f, indent=2)
    
    def _validate_date(self, date_str: str) -> datetime:
        try:
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            if date_obj.date() < datetime.now().date():
                raise HTTPException(status_code=400, detail="Cannot book appointments in the past")
            return date_obj
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    
    def _time_to_minutes(self, time_str: str) -> int:
        """Convert HH:MM to minutes since midnight"""
        try:
            hours, minutes = map(int, time_str.split(':'))
            return hours * 60 + minutes
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid time format: {time_str}")
    
    def _minutes_to_time(self, minutes: int) -> str:
        """Convert minutes since midnight to HH:MM"""
        hours = minutes // 60
        mins = minutes % 60
        return f"{hours:02d}:{mins:02d}"
    
    def _get_existing_appointments(self, date: str) -> List[Dict]:
        return self.schedule_data.get("existing_appointments", {}).get(date, [])
    
    def _is_time_available(self, date: str, start_minutes: int, duration: int) -> bool:
        end_minutes = start_minutes + duration
        existing_appointments = self._get_existing_appointments(date)
        
        for appointment in existing_appointments:
            appt_start = self._time_to_minutes(appointment["start_time"])
            appt_end = self._time_to_minutes(appointment["end_time"])
            
            # Check for overlap
            if not (end_minutes <= appt_start or start_minutes >= appt_end):
                return False
        
        return True
    
    def _is_within_clinic_hours(self, start_minutes: int, duration: int) -> bool:
        clinic_hours = self.schedule_data["clinic_hours"]
        clinic_start = self._time_to_minutes(clinic_hours["start"])
        clinic_end = self._time_to_minutes(clinic_hours["end"])
        lunch_start = self._time_to_minutes(clinic_hours["lunch_break"]["start"])
        lunch_end = self._time_to_minutes(clinic_hours["lunch_break"]["end"])
        
        end_minutes = start_minutes + duration
        
        # Check if within clinic hours
        if start_minutes < clinic_start or end_minutes > clinic_end:
            return False
        
        # Check if overlaps with lunch break
        if not (end_minutes <= lunch_start or start_minutes >= lunch_end):
            return False
        
        return True
    
    def get_availability(self, request: AvailabilityRequest) -> AvailabilityResponse:
        # Validate date
        self._validate_date(request.date)
        
        # Get appointment duration
        durations = self.schedule_data["appointment_durations"]
        if request.appointment_type not in durations:
            raise HTTPException(status_code=400, detail="Invalid appointment type")
        
        duration = durations[request.appointment_type]
        
        # Generate time slots
        clinic_hours = self.schedule_data["clinic_hours"]
        start_minutes = self._time_to_minutes(clinic_hours["start"])
        end_minutes = self._time_to_minutes(clinic_hours["end"])
        
        slots = []
        current_time = start_minutes
        
        while current_time + duration <= end_minutes:
            slot_start = self._minutes_to_time(current_time)
            slot_end = self._minutes_to_time(current_time + duration)
            
            # Check if slot is within clinic hours and available
            is_available = (
                self._is_within_clinic_hours(current_time, duration) and
                self._is_time_available(request.date, current_time, duration)
            )
            
            slots.append(TimeSlot(
                start_time=slot_start,
                end_time=slot_end,
                available=is_available
            ))
            
            # Move to next slot (15-minute intervals)
            current_time += 15
        
        return AvailabilityResponse(
            date=request.date,
            appointment_type=request.appointment_type,
            available_slots=slots
        )
    
    def book_appointment(self, request: BookingRequest) -> BookingResponse:
        # Validate date
        self._validate_date(request.date)
        
        # Validate appointment type
        durations = self.schedule_data["appointment_durations"]
        if request.appointment_type not in durations:
            raise HTTPException(status_code=400, detail="Invalid appointment type")
        
        duration = durations[request.appointment_type]
        start_minutes = self._time_to_minutes(request.start_time)
        
        # Check if time is within clinic hours
        if not self._is_within_clinic_hours(start_minutes, duration):
            raise HTTPException(status_code=400, detail="Requested time is outside clinic hours")
        
        # Check if time slot is available
        if not self._is_time_available(request.date, start_minutes, duration):
            raise HTTPException(status_code=409, detail="Time slot is not available")
        
        # Generate booking details
        booking_id = f"APPT-{datetime.now().strftime('%Y')}-{uuid.uuid4().hex[:6].upper()}"
        confirmation_code = uuid.uuid4().hex[:6].upper()
        end_time = self._minutes_to_time(start_minutes + duration)
        
        # Add appointment to schedule
        if request.date not in self.schedule_data["existing_appointments"]:
            self.schedule_data["existing_appointments"][request.date] = []
        
        new_appointment = {
            "start_time": request.start_time,
            "end_time": end_time,
            "type": request.appointment_type,
            "patient": request.patient.name,
            "booking_id": booking_id,
            "confirmation_code": confirmation_code,
            "reason": request.reason,
            "email": request.patient.email,
            "phone": request.patient.phone
        }
        
        self.schedule_data["existing_appointments"][request.date].append(new_appointment)
        self._save_schedule_data()
        
        return BookingResponse(
            booking_id=booking_id,
            status="confirmed",
            confirmation_code=confirmation_code,
            details={
                "appointment_type": request.appointment_type,
                "date": request.date,
                "start_time": request.start_time,
                "end_time": end_time,
                "duration_minutes": duration,
                "patient": {
                    "name": request.patient.name,
                    "email": request.patient.email,
                    "phone": request.patient.phone
                },
                "reason": request.reason,
                "clinic_info": {
                    "name": "HealthCare Plus Clinic",
                    "phone": "+1-555-123-4567"
                }
            }
        )