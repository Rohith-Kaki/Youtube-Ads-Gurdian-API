#main execution entry point

import uuid
import json
import logging
from pprint import pprint
from dotenv import load_dotenv
load_dotenv(override=True)

from backend.src.graph.workflow import app

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s'
)

logger = logging.getLogger("main-runner")

def run_cli_simulation():
    """
    simulates the video compliance audit request
    """
    session_id = str(uuid.uuid4())
    logger.info(f"Starting Audit Session: {session_id}")

    initial_inputs = {
        "video_url": "https://youtu.be/PQC7O0EJqx0",
        "video_id": f"vid_{session_id[:8]}",
        "compilance_results": [],
        "errors": []
    }
    print("n-----Initializing workflow")
    print(f"input: {json.dumps(initial_inputs, indent=2)}")

    try:
        final_state = app.invoke(initial_inputs,config={
        "run_name": "video_compliance_audit"
    })
        print("\n-----workflow execution complete-------")
        print("\n compliance Audti report ==")
        print(f"Video ID: {final_state.get("video_id")}")
        print(f"Stauts: {final_state.get('final_status')}")
        print("\n [VIOLATIONS DETECTED]")
        results = final_state.get('compilance_results', [])
        if results:
            for issue in results:
                print(f"-[{issue.get('severity')}] - [{issue.get('category')}] : [{issue.get('description')}]")
        else:
            print("No violations detected")
        print("\n[FINAL SUMMARY]")
        print(final_state.get('final_report'))

    except Exception as e:
        logger.error(f"workflow execution has failed: {str(e)}")
        raise e

if __name__ == "__main__":
    run_cli_simulation()