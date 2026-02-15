# Youtube Ads Gurdian

> An end-to-end deployable AI system that analyzes youtube advertisements for regulatory compliance using speech analysis, OCR, semantic document retrieval, and LLM-based auditing.


## Table of Contents

- Overview
- Project Structure
- System Architecture
- Tech Stack
- GCP Configuration
- Local Setup
- Environment Variables
- Running the Application
- API Usage

## Overview

This system automatically audits marketing or advertisement videos to check if they follow **YouTube compliance guidelines**.

It analyzes:
- **Spoken content** (speech/transcript)
- **On-screen text** (OCR)

The system then identifies any policy violations and generates a compliance report.


## Project Structure

```
backend/
    └── src/
        ├── api/
        │   └── server.py
        ├── graph/
        │   ├── __init__.py
        │   ├── nodes.py
        │   ├── state.py
        │   └── workflow.py
        └── services/
            ├── __init__.py
            └── video_indexer.py
```


## What the system does

1. Accepts a video URL
2. Downloads the video
3. Uploads it to Google Cloud Storage
4. Extracts:
   - Speech transcript
   - On-screen text (OCR)
5. Retrieves relevant regulatory rules from PDFs using Vertex AI Search
6. Sends context to an LLM
7. Generates a structured compliance report

---

# System Architecture

