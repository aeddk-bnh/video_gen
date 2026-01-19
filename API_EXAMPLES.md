# API Usage Examples

Complete examples for interacting with the YouTube-to-AI Video Generator API.

## Table of Contents

1. [Authentication](#authentication) (Future)
2. [Create Project](#create-project)
3. [Monitor Progress](#monitor-progress)
4. [Get Project Details](#get-project-details)
5. [List All Projects](#list-all-projects)
6. [Get Scenes](#get-scenes)
7. [Regenerate Scene](#regenerate-scene)
8. [Download Video](#download-video)
9. [Download Subtitles](#download-subtitles)
10. [Delete Project](#delete-project)
11. [Error Handling](#error-handling)

---

## Base URL

```
http://localhost:8000
```

For production, replace with your domain.

---

## Create Project

Start a new video generation project.

### Request

```http
POST /api/v1/projects
Content-Type: application/json

{
  "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "target_word_count": 500,
  "language": "en",
  "video_format": "16:9",
  "visual_style": "cinematic",
  "voice_style": "male-neutral"
}
```

### cURL Example

```bash
curl -X POST "http://localhost:8000/api/v1/projects" \
  -H "Content-Type: application/json" \
  -d '{
    "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "target_word_count": 500,
    "language": "en",
    "visual_style": "cinematic",
    "voice_style": "male-neutral"
  }'
```

### Python Example

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/projects",
    json={
        "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "target_word_count": 500,
        "language": "en",
        "visual_style": "cinematic",
        "voice_style": "male-neutral"
    }
)

project = response.json()
project_id = project["id"]
print(f"Project created: {project_id}")
```

### JavaScript Example

```javascript
const response = await fetch('http://localhost:8000/api/v1/projects', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    youtube_url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
    target_word_count: 500,
    language: 'en',
    visual_style: 'cinematic',
    voice_style: 'male-neutral'
  })
});

const project = await response.json();
console.log('Project created:', project.id);
```

### Response

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "target_word_count": 500,
  "language": "en",
  "video_format": "16:9",
  "visual_style": "cinematic",
  "voice_style": "male-neutral",
  "status": "CREATED",
  "error_message": null,
  "video_duration_seconds": null,
  "scenes_count": 0,
  "final_video_path": null,
  "subtitle_path": null,
  "created_at": "2026-01-07T12:00:00Z",
  "updated_at": "2026-01-07T12:00:00Z"
}
```

---

## Monitor Progress

Poll the project status to track progress.

### Request

```http
GET /api/v1/projects/{project_id}
```

### Python Polling Example

```python
import requests
import time

def wait_for_completion(project_id, timeout=1800):
    """Poll until project completes or times out."""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        response = requests.get(f"http://localhost:8000/api/v1/projects/{project_id}")
        project = response.json()
        
        status = project["status"]
        print(f"Status: {status}")
        
        if status == "COMPLETED":
            print("✅ Video generation complete!")
            return project
        elif status == "FAILED":
            print(f"❌ Failed: {project['error_message']}")
            return None
        
        time.sleep(10)  # Check every 10 seconds
    
    print("⏱️ Timeout reached")
    return None

# Usage
project = wait_for_completion("550e8400-e29b-41d4-a716-446655440000")
if project:
    print(f"Download: {project['final_video_path']}")
```

### Status Progression

Typical status flow:
```
CREATED → TRANSCRIBING → SCRIPTING → MEDIA_GENERATION → RENDERING → COMPLETED
```

Estimated times:
- TRANSCRIBING: 30-120 seconds
- SCRIPTING: 60-180 seconds
- MEDIA_GENERATION: 5-15 minutes (depends on scene count)
- RENDERING: 2-5 minutes

---

## Get Project Details

### Request

```http
GET /api/v1/projects/{project_id}
```

### cURL Example

```bash
curl "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000"
```

### Response (Completed Project)

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "target_word_count": 500,
  "language": "en",
  "video_format": "16:9",
  "visual_style": "cinematic",
  "voice_style": "male-neutral",
  "status": "COMPLETED",
  "error_message": null,
  "video_duration_seconds": 212.5,
  "scenes_count": 10,
  "final_video_path": "/path/to/final.mp4",
  "subtitle_path": "/path/to/final.srt",
  "created_at": "2026-01-07T12:00:00Z",
  "updated_at": "2026-01-07T12:15:30Z"
}
```

---

## List All Projects

### Request

```http
GET /api/v1/projects
```

### cURL Example

```bash
curl "http://localhost:8000/api/v1/projects"
```

### Response

```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "status": "COMPLETED",
    "created_at": "2026-01-07T12:00:00Z",
    ...
  },
  {
    "id": "660e8400-e29b-41d4-a716-446655440001",
    "status": "MEDIA_GENERATION",
    "created_at": "2026-01-07T13:00:00Z",
    ...
  }
]
```

---

## Get Scenes

Retrieve all scenes for a project.

### Request

```http
GET /api/v1/projects/{project_id}/scenes
```

### cURL Example

```bash
curl "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000/scenes"
```

### Response

```json
[
  {
    "scene_id": 1,
    "text": "In the heart of the digital age, a revolution is unfolding.",
    "image_prompt": "Futuristic digital landscape with glowing networks, cinematic composition",
    "estimated_duration": 4.5,
    "image_path": "/media/images/550e8400.../scene_001.png",
    "audio_path": "/media/audio/550e8400.../scene_001.mp3",
    "actual_duration": 4.2
  },
  {
    "scene_id": 2,
    "text": "Technology is transforming the way we live and work.",
    "image_prompt": "Modern workspace with holographic displays, professional lighting",
    "estimated_duration": 4.0,
    "image_path": "/media/images/550e8400.../scene_002.png",
    "audio_path": "/media/audio/550e8400.../scene_002.mp3",
    "actual_duration": 3.8
  }
]
```

---

## Regenerate Scene

Regenerate media for a specific scene (if you're not happy with the result).

### Request

```http
POST /api/v1/projects/{project_id}/scenes/{scene_id}/regenerate
```

### cURL Example

```bash
curl -X POST "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000/scenes/5/regenerate"
```

### Response

```json
{
  "message": "Scene 5 regeneration started"
}
```

Note: This triggers an async task. Poll the project to check when regeneration completes.

---

## Download Video

Download the final rendered video.

### Request

```http
GET /api/v1/projects/{project_id}/download
```

### cURL Example

```bash
curl "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000/download" \
  -o final_video.mp4
```

### Python Example

```python
import requests

project_id = "550e8400-e29b-41d4-a716-446655440000"
response = requests.get(
    f"http://localhost:8000/api/v1/projects/{project_id}/download",
    stream=True
)

with open("final_video.mp4", "wb") as f:
    for chunk in response.iter_content(chunk_size=8192):
        f.write(chunk)

print("✅ Video downloaded successfully!")
```

### Response

Binary video file (video/mp4)

---

## Download Subtitles

Download the subtitle file (SRT format).

### Request

```http
GET /api/v1/projects/{project_id}/subtitles
```

### cURL Example

```bash
curl "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000/subtitles" \
  -o subtitles.srt
```

### Response

```srt
1
00:00:00,000 --> 00:00:04,200
In the heart of the digital age,
a revolution is unfolding.

2
00:00:04,200 --> 00:00:08,000
Technology is transforming
the way we live and work.
```

---

## Delete Project

Delete a project and its associated files.

### Request

```http
DELETE /api/v1/projects/{project_id}
```

### cURL Example

```bash
curl -X DELETE "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000"
```

### Response

```
204 No Content
```

---

## Error Handling

### Common Error Responses

#### 404 Not Found

```json
{
  "detail": "Project 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

#### 400 Bad Request

```json
{
  "detail": "Video not ready. Current status: MEDIA_GENERATION"
}
```

#### 422 Validation Error

```json
{
  "detail": [
    {
      "loc": ["body", "target_word_count"],
      "msg": "ensure this value is greater than or equal to 100",
      "type": "value_error.number.not_ge"
    }
  ]
}
```

#### 500 Internal Server Error

```json
{
  "detail": "Failed to create project: OpenAI API error"
}
```

### Python Error Handling Example

```python
import requests

try:
    response = requests.post(
        "http://localhost:8000/api/v1/projects",
        json={
            "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "target_word_count": 500
        }
    )
    response.raise_for_status()  # Raise exception for 4xx/5xx
    
    project = response.json()
    print(f"Success: {project['id']}")

except requests.exceptions.HTTPError as e:
    if e.response.status_code == 422:
        print(f"Validation error: {e.response.json()['detail']}")
    elif e.response.status_code == 500:
        print(f"Server error: {e.response.json()['detail']}")
    else:
        print(f"HTTP error: {e}")

except requests.exceptions.RequestException as e:
    print(f"Request failed: {e}")
```

---

## Complete Workflow Example

### Python Script

```python
#!/usr/bin/env python3
"""Complete workflow: Create project and download video."""

import requests
import time
import sys

BASE_URL = "http://localhost:8000"

def create_project(youtube_url, word_count=500):
    """Create a new video project."""
    response = requests.post(
        f"{BASE_URL}/api/v1/projects",
        json={
            "youtube_url": youtube_url,
            "target_word_count": word_count,
            "language": "en",
            "visual_style": "cinematic",
            "voice_style": "male-neutral"
        }
    )
    response.raise_for_status()
    return response.json()

def wait_for_completion(project_id, timeout=1800):
    """Wait for project to complete."""
    start = time.time()
    while time.time() - start < timeout:
        response = requests.get(f"{BASE_URL}/api/v1/projects/{project_id}")
        project = response.json()
        
        status = project["status"]
        print(f"⏳ Status: {status}")
        
        if status == "COMPLETED":
            return project
        elif status == "FAILED":
            raise Exception(f"Failed: {project['error_message']}")
        
        time.sleep(10)
    
    raise Exception("Timeout")

def download_video(project_id, output_file="output.mp4"):
    """Download the final video."""
    response = requests.get(
        f"{BASE_URL}/api/v1/projects/{project_id}/download",
        stream=True
    )
    response.raise_for_status()
    
    with open(output_file, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    
    print(f"✅ Video saved to {output_file}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python workflow.py <youtube_url>")
        sys.exit(1)
    
    youtube_url = sys.argv[1]
    
    # Create project
    print("🚀 Creating project...")
    project = create_project(youtube_url)
    project_id = project["id"]
    print(f"✅ Project created: {project_id}")
    
    # Wait for completion
    print("⏳ Waiting for completion...")
    project = wait_for_completion(project_id)
    
    # Download video
    print("📥 Downloading video...")
    download_video(project_id, f"video_{project_id}.mp4")
    
    print("🎉 Done!")
```

Run:
```bash
python workflow.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

---

## Rate Limiting (Future)

When rate limiting is implemented:

```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1641552000

{
  "detail": "Rate limit exceeded. Try again in 3600 seconds."
}
```

---

For more information, see the [interactive API documentation](http://localhost:8000/docs).
