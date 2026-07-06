from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from netmiko import ConnectHandler
import re

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# AI Summarization Placeholder Function
async def get_ai_summary(logs_data: list):
    # In a real implementation, call the Gemini API here.
    # For now, simulate basic analysis.
    topic_counts = {}
    for log in logs_data:
        topic = log['topic']
        topic_counts[topic] = topic_counts.get(topic, 0) + 1
    
    summary = f"Analyzed {len(logs_data)} log entries. Main topics detected: {', '.join([f'{t} ({c})' for t, c in topic_counts.items()])}."
    return summary

@app.get("/", response_class=HTMLResponse)
async def get_dashboard(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={})

@app.post("/analyze", response_class=HTMLResponse)
async def analyze_logs(
    request: Request,
    ip: str = Form(...),
    port: int = Form(22),
    username: str = Form(...),
    password: str = Form(...)
):
    device = {
        'device_type': 'mikrotik_routeros',
        'host': ip,
        'username': username,
        'password': password,
        'port': port,
    }
    
    try:
        with ConnectHandler(**device) as net_connect:
            raw_output = net_connect.send_command("/log print", read_timeout=60)
            
            logs = []
            for line in raw_output.split('\n'):
                match = re.match(r'([A-Z][a-z]{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2})\s+(\S+)\s+(.*)', line)
                if match:
                    logs.append({
                        'timestamp': match.group(1),
                        'topic': match.group(2),
                        'message': match.group(3)
                    })
                else:
                    logs.append({'timestamp': '-', 'topic': 'info', 'message': line})
            
            summary = await get_ai_summary(logs)
            
            return templates.TemplateResponse(
                request=request, 
                name="index.html", 
                context={"logs": logs, "summary": summary, "status": "success"}
            )
    except Exception as e:
        return templates.TemplateResponse(
            request=request, 
            name="index.html", 
            context={"error": str(e), "status": "error"}
        )
