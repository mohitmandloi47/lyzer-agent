# Medical Appointment Scheduling API

A FastAPI-based mock implementation of Calendly integration for medical clinic appointment scheduling.

## Features

- Get available time slots for specific dates and appointment types
- Book appointments with patient information
- Support for multiple appointment types with different durations
- Conflict detection and prevention
- Business hours and lunch break handling
- Clean JSON API responses

## Appointment Types

| Type | Duration | Description |
|------|----------|-------------|
| consultation | 30 minutes | General consultation |
| followup | 15 minutes | Follow-up appointment |
| physical |  minutes | Physical examination |
| specialist | 60 minutes | Specialist consultation |

## Setup Instructions

### 1. Clone and Install Dependencies

```bash
git clone <repository-url>
cd appointment-scheduling-agent
pip install -r requirements.txt


## Pinecone Setup Instructions

### 1. Create Pinecone Account
1. Go to [Pinecone.io](https://www.pinecone.io/)
2. Sign up for a free account
3. Create a new project

### 2. Get Pinecone Credentials
1. In your Pinecone dashboard, go to "API Keys"
2. Copy your API key
3. Note your environment (e.g., "us-east1-gcp")

### 3. Configure Environment Variables
Create a `.env` file with:
```env
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_ENVIRONMENT=your_pinecone_environment
PINECONE_INDEX_NAME=clinic-faq-index
OPENAI_API_KEY=your_openai_api_key_here