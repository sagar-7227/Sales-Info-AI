from pathlib import Path
from fastapi import Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from config import env_bool, env_int, env_str
from graph import run_research

app = FastAPI(title='SalesIntel AI')
BASE = Path(__file__).resolve().parent
app.mount('/static', StaticFiles(directory=BASE / 'static'), name='static')
templates = Jinja2Templates(directory=BASE / 'templates')

@app.get('/')
def home(request: Request):
    return templates.TemplateResponse(request=request, name='index.html')

class ResearchRequest(BaseModel):
    company_name: str = Field(min_length=env_int('COMPANY_MIN_LEN', 2), max_length=env_int('COMPANY_MAX_LEN', 100))

@app.get('/health')
def health():
    return {'status':'ok','demo':env_bool('DEMO_MODE', True)}

@app.post('/research')
def research(request: ResearchRequest):
    demo = env_bool('DEMO_MODE', True)
    if not demo and not all(env_str(k) for k in ('TREG_API_KEY','GROQ_API_KEY')):
        raise HTTPException(503,'Configure both TREG_API_KEY and GROQ_API_KEY in .env')
    try:
        return run_research(request.company_name,demo)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host=env_str('APP_HOST', '127.0.0.1'),
        port=env_int('APP_PORT', 8000),
        reload=env_bool('APP_RELOAD', False),
    )
