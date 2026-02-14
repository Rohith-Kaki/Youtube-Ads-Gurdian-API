import json
import os
import logging
import re
from langsmith import traceable
from typing import Dict, List, Any
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
from google.cloud import discoveryengine_v1 as discoveryengine

from backend.src.graph.state import CompilanceIssue, VideoAuditState

from backend.src.services.video_indexer import VideoIndexerService

load_dotenv()

logger = logging.getLogger("QAPipeline")
logging.basicConfig(level=logging.INFO)


#AI data store retrieval config
logging.info(f"----[ Vertex AI Data Store Config]: Creating a client for AI Data store retrival")

PROJECT_ID = os.getenv("GCP_PROJECT_ID")
LOCATION = "global"
DATA_STORE_ID = os.getenv("GCP_VERTEX_DATA_STORE_ID")
    
search_client = discoveryengine.SearchServiceClient()

SERVING_CONFIG = (
    f"projects/{PROJECT_ID}/locations/{LOCATION}"
    f"/collections/default_collection"
    f"/dataStores/{DATA_STORE_ID}"
    f"/servingConfigs/default_config"
)

def retrieve_rules_from_datastore(query_text, k=3):
    request = discoveryengine.SearchRequest(
        serving_config=SERVING_CONFIG,
        query=query_text[:5000],  # truncate long queries
        page_size=k,
        content_search_spec=discoveryengine.SearchRequest.ContentSearchSpec(
            extractive_content_spec=discoveryengine.SearchRequest.ContentSearchSpec.ExtractiveContentSpec(
                max_extractive_answer_count=k
            )
        ),
    )

    response = search_client.search(request)

    contexts = []

    for result in response.results:
        derived = result.document.derived_struct_data

        if "extractive_answers" in derived:
            for ans in derived["extractive_answers"]:
                content = ans.get("content", "")
                if content:
                    contexts.append(content)

    return "\n\n".join(contexts)


# Node 1: Indexer
def index_video_node(state: VideoAuditState) -> Dict[str, Any]:
    """
    Downloads the yt video from url and stores it in the GCS bucket
    uploads via Cloud Video Intelligence API to bucket, extracts insights
    """

    video_url = state.get("video_url")
    video_id_input = state.get("video_id", "video_demo")

    logger.info(f"-----[Node: Indexer] Processing: {video_url}")

    local_file_name = "temp_audit_video.mp4"

    try:
        vi_service = VideoIndexerService()
        #1. download the video if it contains "youtube in the url" via yt-dlp
        if any(domain in video_url for domain in ["youtube.com", "youtu.be", "youtube.in"]):
            local_path = vi_service.download_yt_video(video_url, output_path=local_file_name)
        else:
            raise Exception("Please provide a vaild youtube video link.")
        
        #2. upload to Google cloud storage bucket
        gcs_uri = vi_service.upload_video(local_path, video_name=video_id_input)
        logger.info(f"Upload Success: {gcs_uri}")

        #3. cleanup
        if os.path.exists(local_path):
            os.remove(local_path)

         # 4. Process with Video Intelligence
        speech_annotation, text_annotation = vi_service.process_video(gcs_uri)
        logger.info(f"Both annotation_result obtained")

         # 5. Extract transcript + OCR
        clean_data = vi_service.extract_data(speech_annotation, text_annotation)
        logger.info("[Node: Indexer] Extraction Complete")

        return {
            "transcript": clean_data["transcript"],
            "ocr_text": clean_data["ocr_text"],
            "video_metadata": clean_data["video_metadata"]
        }
    
    except Exception as e:
        logger.error(f"Cloud Video Intelligence API FAIL: {e}")
        return {
            "error": [str(e)],
            "final_status": "FAIL",
            "transcript": "",
            "ocr_text": []
        }
    
#Node:2 Compliance Auditor
def audio_content_node(state: VideoAuditState) -> Dict[str, Any]:
    """
    perfoms RAG to audit the content
    """
    logger.info("------[Node: Auditor]: querying knowledge base and LLM")
    transcript = state.get("transcript", "")
    if not transcript:
        logger.warning("No transcript available. Skipping audit.....")
        return {
            "final_status": "FAIL",
            "final_report": "Audit Skipped because video processing failed (no transcript)"
        }
    
    #initialize llm 
    llm = ChatGroq(
        model = os.getenv("GROQ_MODEL_NAME"),
        temperature=0.0
    )

    ocr_text = state.get("ocr_text", [])
    query_text = f"{transcript} {''.join(ocr_text)}" #joining the the transcript and the ocr text

    #RAG Retrival
    retrieved_rules = retrieve_rules_from_datastore(query_text, k=3)
    print(f"retrieved_rules:{retrieved_rules}")
    system_prompt = f"""
        You are senior brand compilance auditor.
        OFFICIAL REGULATORY RULES:
        {retrieved_rules}
        INSTRUCTIONS:
            1. Analyze the Transcript and OCR text below.
            2. Identify ANY violations of the rules.
            3. Return strictly JSON in the following format:
                {{
                    "compilance_results":
                        {{
                            "category": "Claim Validation",
                            "severity": "CRITICAL",
                            "description": "Explanation of the violation..."
                        }}
                    ],
                    "status": "FAIL",
                    "final_report": "Summary of findings.."
                }}
                If no violations are found, set "status" to "PASS" and "compilance_results" to [].
    """

    user_message = f"""
        VIDEO_METADATA: {state.get('video_metadata', {})}
        TRANSCRIPT: {transcript}
        ON-SCREEN-TEXT OCR: {ocr_text}
    """
    try:
        response = llm.invoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_message)
            ]
        )
        content = response.content
        if "```" in content:
            content = re.search(r"```(?:json)?(.+?)```", content, re.DOTALL).group(1)
        audit_data = json.loads(content.strip())
        print(f'audit_data:{audit_data}')
        return {
            "compilance_results": audit_data.get("compilance_results", []),
            "final_status": audit_data.get("status", "FAIL"),
            "final_report": audit_data.get("final_report", "No Report genereated")
        }
        
    except Exception as e:
        logger.error(f"System error in Auditor Node: {str(e)}")
        logger.error(f"RAW LLM RESPONSE: {response.content if 'response' in locals() else 'None'}")
        return {
            "errors": [str(e)],
            "final_status": "FAIL"
        }