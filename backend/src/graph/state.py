import operator
from typing import Annotated, List, Dict, Optional, Any, TypedDict

class CompilanceIssue(TypedDict):
    """
    Report generated for any videos viloating the rules
    """
    category: str
    description: str
    severity: str
    timestamp: Optional[str]

#global graph state
class VideoAuditState(TypedDict):
    """
    Defines data schema for langgraph execution content
    The class holds the entire info about the audit
    from url to final_report
    """
    #input params
    video_url: str
    video_id: str #extracted from the url
    local_file_path: Optional[str]
    video_metadata: Dict[str, Any]
    transcript: Optional[str] #Speech_to_text
    ocr_text: list[str]

    #analysis output
    compilance_results: Annotated[List[CompilanceIssue], operator.add]

    #final deliverables
    final_status: str #pass or fail
    final_report: str #markdown format

    #system observability
    # errors: API timeout etc
    errors: Annotated[List[str], operator.add]