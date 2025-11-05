import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "Medical Appointment Scheduling API" in response.json()["message"]

def test_get_availability():
    response = client.get("/api/calendly/availability?date=2024-01-20&appointment_type=consultation")
    assert response.status_code == 200
    data = response.json()
    assert "available_slots" in data
    assert data["appointment_type"] == "consultation"

def test_get_availability_invalid_date():
    response = client.get("/api/calendly/availability?date=2023-01-01&appointment_type=consultation")
    assert response.status_code == 400

def test_book_appointment():
    booking_data = {
        "appointment_type": "consultation",
        "date": "2024-01-25",
        "start_time": "10:00",
        "patient": {
            "name": "Test Patient",
            "email": "test@example.com",
            "phone": "+1-555-0123"
        },
        "reason": "Regular checkup"
    }
    response = client.post("/api/calendly/book", json=booking_data)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "confirmed"
    assert "booking_id" in data
    assert "confirmation_code" in data

def test_book_appointment_invalid_time():
    booking_data = {
        "appointment_type": "consultation",
        "date": "2024-01-25",
        "start_time": "08:00",  # Before clinic hours
        "patient": {
            "name": "Test Patient",
            "email": "test@example.com",
            "phone": "+1-555-0123"
        },
        "reason": "Regular checkup"
    }
    response = client.post("/api/calendly/book", json=booking_data)
    assert response.status_code == 400


def test_ask_faq_basic():
    faq_data = {
        "question": "What are your clinic hours?"
    }
    response = client.post("/api/ask-faq", json=faq_data)
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "sources" in data
    assert "confidence" in data
    assert "9:00 AM" in data["answer"] or "hours" in data["answer"].lower()

def test_ask_faq_insurance():
    faq_data = {
        "question": "Do you accept Blue Cross insurance?"
    }
    response = client.post("/api/ask-faq", json=faq_data)
    assert response.status_code == 200
    data = response.json()
    assert "Blue Cross" in data["answer"] or "insurance" in data["answer"].lower()

def test_ask_faq_parking():
    faq_data = {
        "question": "Where can I park?"
    }
    response = client.post("/api/ask-faq", json=faq_data)
    assert response.status_code == 200
    data = response.json()
    assert "parking" in data["answer"].lower() or "garage" in data["answer"].lower()

def test_ask_faq_with_context():
    # First question
    faq_data1 = {
        "question": "Where is the clinic located?"
    }
    response1 = client.post("/api/ask-faq", json=faq_data1)
    context_id = response1.json().get("context_id")
    
    # Follow-up question
    faq_data2 = {
        "question": "What about parking?",
        "context": ["Where is the clinic located?"]
    }
    response2 = client.post("/api/ask-faq", json=faq_data2)
    assert response2.status_code == 200
    data = response2.json()
    assert "parking" in data["answer"].lower()