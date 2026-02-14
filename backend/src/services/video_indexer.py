# connector between python and google Cloud Video Intelligence API

from google.cloud import videointelligence_v1 as videointelligence
from google.cloud import storage
from dotenv import load_dotenv
import os
import logging
import yt_dlp
from google.protobuf.json_format import MessageToDict
import json
logger = logging.getLogger("Video Indexer")

load_dotenv()

class VideoIndexerService:

    def __init__(self):
        self.bucket_name = os.getenv("GCP_STORAGE_BUCKET")
        self.storage_client = storage.Client()
        self.video_client = videointelligence.VideoIntelligenceServiceClient()
    
    def download_yt_video(self, url, output_path="temp_video.mp4"):
        logger.info(f"Downloading youtube video: {url}")
        ydl_opts = {
            "outtmpl": output_path,
            "format": "best",
            "quiet": False,
            "no_warnings": False,
            'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
            'http_headers':{
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        }
        try: 
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            logger.info("Download completed !!")
            return output_path
        except Exception as e:
            raise Exception(f"Youtube video Download failed: {str(e)}")

    # ---------- Upload to GCS ----------
    def upload_video(self, local_path, video_name):
        bucket = self.storage_client.bucket(self.bucket_name)
        blob = bucket.blob(f"videos/{video_name}.mp4")
        blob.upload_from_filename(local_path)
        return f"gs://{self.bucket_name}/videos/{video_name}.mp4"

    # ---------- Call Video Intelligence ----------
    def process_video(self, gcs_uri):
        speech_config = videointelligence.SpeechTranscriptionConfig(
            language_code="en-US",
            enable_automatic_punctuation=True,
        )

        context = videointelligence.VideoContext(
            speech_transcription_config=speech_config
        )
        logger.info("Starting Video Intelligence (Speech + OCR)...")

        operation_speech = self.video_client.annotate_video(
            request={
                "input_uri": gcs_uri,
                "features": [videointelligence.Feature.SPEECH_TRANSCRIPTION],
                "video_context": context,
            }
        )
        operation_text = self.video_client.annotate_video(
            request={
                "input_uri": gcs_uri,
                "features": [videointelligence.Feature.TEXT_DETECTION],
            }
        )

        logger.info("Video Intelligence processing started...")
        speech_result = operation_speech.result(timeout=900)
        logger.info("speech results obtained, starting process for text result")
        text_result = operation_text.result(timeout=900)
        logger.info("text result obtained, Video Intelligence processing completed.")

        speech_annotation = speech_result.annotation_results[0]
        text_annotation = text_result.annotation_results[0]
        open("text.json", "w", encoding="utf-8").write(
            json.dumps(MessageToDict(text_annotation._pb), indent=2)
        )

        open("speech.json", "w", encoding="utf-8").write(
            json.dumps(MessageToDict(speech_annotation._pb), indent=2)
        )
        return speech_annotation, text_annotation

    # ---------- Extract clean data ----------
    def extract_data(self, speech_annotation, text_annotation):
        # Transcript
        transcript_parts = []
        for speech in speech_annotation.speech_transcriptions:
            for alt in speech.alternatives:
                transcript_parts.append(alt.transcript)

        transcript = " ".join(transcript_parts)

        # OCR
        ocr = []
        for text in text_annotation.text_annotations:
            ocr.append(text.text)

        return {
            "transcript": transcript,
            "ocr_text": ocr,
            "video_metadata": {
                "duration_sec": speech_annotation.segment.end_time_offset.seconds
            },
        }
