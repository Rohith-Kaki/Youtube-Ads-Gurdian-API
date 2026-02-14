import uuid
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv
load_dotenv(override=True)


from backend.src.graph.workflow import app as compliance_graph

logging.basicConfig(
    level=logging.INFO
)
logger = logging.getLogger("api-server")


app = FastAPI(
    title = "Youtube Ads Gurdian API",
    description = "API for audtiting the video content against the youtube brand compliance rules.",
    version= "1.0.0"
)

class AuditRequest(BaseModel):
    video_url: str

class ComplianceIssue(BaseModel):
    category: str
    description: str
    severity: str

class AuditResponse(BaseModel):
    session_id: str
    video_id: str
    status: str
    final_report: str
    compilance_results: List[ComplianceIssue]


@app.post("/audit", response_model = AuditResponse)

async def audit_video(request: AuditRequest):
    session_id = str(uuid.uuid4())
    video_id_short = f"vid_{session_id[:8]}"
    logger.info(f"received the audit request: {request.video_url} (session: {session_id})")
    
    initial_inputs = {
        "video_url": request.video_url,
        "video_id": video_id_short,
        "compilance_results": [],
        "errors": []
    }
    try:
        final_state = compliance_graph.invoke(initial_inputs)
        return AuditResponse(
            session_id = session_id,
            video_id = final_state.get('video_id'),
            status = final_state.get('final_status', "UNKOWN"),
            final_report = final_state.get("final_report", "No reports generated"),
            compilance_results = final_state.get("compilance_results", [])
        )
    except Exception as e:
        logger.error(f"Audti Failed: {str(e)}")
        raise HTTPException(
            status_code = 500,
            detail = f"Workflow Execution Failed: {str(e)}"
        )
    
@app.get("/health")
def health():
    return {"status":"ok", "service":"Youtube Ads Gurdian API"}