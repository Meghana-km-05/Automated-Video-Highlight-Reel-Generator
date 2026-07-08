<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"><title>AI Video Highlight Generator</title>
    <style>
        body { font-family: system-ui; padding: 40px; background: #0f172a; color: #f8fafc; }
        .card { max-width: 500px; margin: 0 auto; background: #1e293b; padding: 30px; border-radius: 8px; border: 1px solid #334155; }
        .progress-bar { width: 100%; background: #334155; height: 10px; border-radius: 5px; margin: 20px 0; display: none; overflow: hidden; }
        .progress-fill { height: 100%; background: #38bdf8; width: 0%; transition: width 0.3s; }
        .hl-item { background: #0f172a; padding: 10px; margin: 5px 0; border-radius: 4px; color: #38bdf8; font-family: monospace; }
    </style>
</head>
<body>
<div class="card">
    <h2>Highlight Reel Generator</h2>
    <input type="file" id="videoFile" accept="video/*" style="margin: 20px 0;">
    <button onclick="uploadVideo()" style="width: 100%; padding: 12px; background: #38bdf8; color: #0f172a; font-weight: bold; border: none; border-radius: 4px; cursor: pointer;">Upload & Analyze</button>
    
    <div class="progress-bar" id="pBar"><div class="progress-fill" id="pFill"></div></div>
    <div id="statusText" style="margin-top: 15px; font-weight: bold;"></div>
    <div id="highlights" style="margin-top: 20px;"></div>
</div>

<script>
    let pollInterval;
    async function uploadVideo() {
        const fileInput = document.getElementById('videoFile');
        if (!fileInput.files[0]) return alert("Select a video file first.");
        
        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        
        document.getElementById('pBar').style.display = 'block';
        document.getElementById('statusText').textContent = "Uploading video source package...";
        
        const res = await fetch('http://127.0.0.1:8000/api/upload', { method: 'POST', body: formData });
        const data = await res.json();
        
        pollStatus(data.job_id);
    }

    function pollStatus(jobId) {
        pollInterval = setInterval(async () => {
            const res = await fetch(`http://127.0.0.1:8000/api/status/${jobId}`);
            const data = await res.json();
            
            document.getElementById('pFill').style.style.width = `${data.progress}%`;
            document.getElementById('statusText').textContent = `Pipeline Engine Status: ${data.status} (${data.progress}%)`;
            
            if(data.status === "Completed") {
                clearInterval(pollInterval);
                const container = document.getElementById('highlights');
                container.innerHTML = '<h3>Detected High-Action Windows:</h3>';
                data.highlights.forEach(h => {
                    container.innerHTML += `<div class="hl-item">🎬 High Kinetic Delta at ${h}</div>`;
                });
            }
        }, 1500);
    }
</script>
</body>
</html>
