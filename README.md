# Youtube Ads Guardian

> An end-to-end deployable AI system that analyzes youtube advertisements for regulatory compliance using speech analysis, OCR, semantic document retrieval, and LLM-based auditing.


## Table of Contents

- [Overview](#overview)
- [Project Structure](#project-structure)
- [Flow Summary](#flow-summary)
- [Tech Stack](#tech-stack)
- [GCP Configuration](#gcp-configuration)
- [LangSmith Configuration](#langSmith-configuration)
- [Local Setup](#local-setup)
- [Environment Variables](#environment-variables)
- [Running the Application](#running-the-application)
- [LangSmith Observability](#langsmith-observability)

## Overview

This system automatically audits marketing or advertisement videos to check if they follow **YouTube compliance guidelines**.

It analyzes:
- **Spoken content** (speech/transcript)
- **On-screen text** (OCR)

The system then identifies any policy violations and generates a compliance report.

Built with **Google Cloud**, **LangGraph orchestration**, and **LLM-powered intelligence**, this project demonstrates a production-style pipeline for scalable content moderation and regulatory analysis.


## Project Structure

```
youtube-ads-Guardian-api/
    ├── README.md
    ├── example-service-account-key.json
    ├── extracted_speech.json
    ├── extracted_text.json
    ├── main.py
    ├── pyproject.toml
    ├── .env.example
    ├── .python-version
    └── backend/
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


## Flow Summary

1. Accepts a video URL
2. Downloads the video
3. Uploads it to Google Cloud Storage
4. Extracts:
   - Speech transcript
   - On-screen text (OCR)
5. Retrieves relevant regulatory rules from PDFs using Vertex AI Search
6. Sends context to an LLM
7. Generates a structured compliance report

## Tech Stack
- Python
- Google Cloud
- FastAPI
- LangGraph
- LangSmith

## GCP Configuration
>Follow these steps to set up Google Cloud for the project.

#### 1. Create a Project
- Go to: https://console.cloud.google.com/
- Click **New Project** and create one.

#### 2. Create Service Account

1. Go to **IAM & Admin → Service Accounts**  
   https://console.cloud.google.com/iam-admin/serviceaccounts

2. Click **Create Service Account**

3. Assign the role Project > Editor
4. Open the created account → **Keys** → **Add Key → JSON**

5. Download and and rename to: `service-account-key.json`
6. Place it in the project root

#### Enable API's 
> **Important** Enable these services
- [Cloud Storage](https://console.cloud.google.com/apis/library/storage-component.googleapis.com)

- [Video Intelligence]( https://console.cloud.google.com/apis/library/videointelligence.googleapis.com)

- [Vertex AI](https://console.cloud.google.com/apis/library/aiplatform.googleapis.com)

- [Vertex AI Search / Vector Search](https://console.cloud.google.com/apis/library/vectorsearch.googleapis.com)

#### 4. Create Cloud Storage Bucket
1. Go to: https://console.cloud.google.com/storage  
2. Click **Create Bucket**
3. Upload compliance PDFs from the `/data` folder


#### 5. Create Vertex AI Data Store

1. Go to: https://console.cloud.google.com/vertex-ai/search  
2. Click **Create Data Stores** → Select: **Custom search (general)**  
3. Create a **Data Store** & Select **Cloud Storage**
4. Select **Documents** under **Unstructured Data Import (Document Search & RAG)**
5. Select **One time** under **Synchronization frequency**
6. Connect your GCS bucket: (Where your pdf's are uploaded) `gs://your-bucket-name/`
7. Wait for the documents status to be **Indexed**

#### 6. Deploy the Search App
1. Switch to Apps (left panel)
2. Select: **Custom search (general)**  
3. Multi-region: **Global/us-central1**
4. Select the created `AI Data Store`
5. Click **Deploy** (default settings).


## LangSmith Configuration
1. Go to: `https://smith.langchain.com/`
2. Navigate to: **Settings → API Keys**
3. Create a new API key.

## Local Setup

#### 1. Clone the Repository

```bash
git clone https://github.com/Rohith-Kaki/Youtube-Ads-Guardian-API.git
cd youtube-ads-guardian-api
```

#### 2. Install Dependencies
```bash
pip install uv
uv init
uv sync
```
This will:
- Create a virtual environment
- Install all dependencies from `pyproject.toml`


## Environment Variables
> Copy `.env.example` to `.env` and replace the placeholder values with your actual credentials.

## Running the Application
Start the API server:
```bash
uv run uvicorn backend.src.api.server:app --reload
```
Open in browser:
```bash
http://localhost:8000/docs
```
Test the API
- Find the /audit endpoint
- Click Try it out
- Paste a YouTube advertisement URL
- Execute to get the compliance report

**Wait for the Magic to happen ✨**

## LangSmith Observability
This project supports **LangSmith** for tracing and monitoring LLM calls and workflow execution at each node.

It helps you:
- View full request flow
- Inspect prompts and responses
- Debug failures
- Monitor latency and token usage

> Once the execution is done.
1. Open: https://smith.langchain.com/
2 .Select your project
3. You will see:
    - Graph execution steps
    - Node inputs/outputs
    - LLM calls
    - Errors (if any)
    - Latency
