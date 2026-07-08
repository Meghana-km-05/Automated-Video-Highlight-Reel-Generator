import os
import time
from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import cv2
import numpy as np

app = FastAPI(title="AI Highlight Generator Pipeline")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simulated shared state store for job tracking
JOB_DB = {}

def process_video_frames(video_path: str, job_id: str):
    """
    Background worker task simulating high-intensity compute.
    Analyzes frame-by-frame pixel variance to isolate high-action sequence spikes.
    """
    JOB_DB[job_id] = {"status": "Processing", "progress": 0, "highlights": []}
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        JOB_DB[job_id] = {"status": "Failed", "error": "Codec error processing media stream"}
        return

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    frame_idx = 0
    prev_frame = None
    action_scores = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Downsample frame for fast memory matrix computations
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (160, 120))
        
        if prev_frame is not None:
            # Absolute delta threshold checks between consecutive matrix frames
            diff = cv2.absdiff(gray, prev_frame)
            mean_diff = np.mean(diff)
            action_scores.append((frame_idx / fps, mean_diff))
            
        prev_frame = gray
        frame_idx += 1
        
        if frame_idx % 50 == 0:
            JOB_DB[job_id]["progress"] = int((frame_idx / total_frames) * 100)

    cap.release()
    
    # Isolate highlights where delta energy deviates by 1.8x from running baseline mean
    if action_scores:
        scores_only = [s[1] for s in action_scores]
        threshold = np.mean(scores_only) + (1.8 * np.std(scores_only))
        peaks = [timestamp for timestamp, score in action_scores if score > threshold]
        
        # Group raw timestamps into clean 5-second structural windows
        merged_highlights = []
        if peaks:
            start = peaks[0]
            for p in peaks[1:]:
                if p - start > 5.0:
                    merged_highlights.append(f"{round(start, 2)}s - {round(p, 2)}s")
                    start = p
            merged_highlights.append(f"{round(start, 2)}s - {round(peaks[-1], 2)}s")

        JOB_DB[job_id] = {
            "status": "Completed",
            "progress": 100,
            "highlights": merged_highlights[:5] # Return top 5 clips
        }
    else:
        JOB_DB[job_id] = {"status": "Completed", "progress": 100, "highlights": []}

    if os.path.exists(video_path):
        os.remove(video_path)

@app.post("/api/upload")
async def upload_video(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    job_id = f"job_{int(time.time())}"
    temp_path = f"raw_{job_id}.mp4"
    
    with open(temp_path, "wb") as buffer:
        buffer.write(await file.read())
        
    JOB_DB[job_id] = {"status": "Queued", "progress": 0, "highlights": []}
    background_tasks.add_task(process_video_frames, temp_path, job_id)
    return {"job_id": job_id, "status": "Queued"}

@app.get("/api/status/{job_id}")
async def get_status(job_id: str):
    return JOB_DB.get(job_id, {"status": "Not Found"})
