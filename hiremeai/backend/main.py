import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from groq import Groq
from pydantic import BaseModel, Field
from pypdf import PdfReader

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import json

load_dotenv()
my_api_key = os.getenv("GROQ_API_KEY")

if not my_api_key:
    raise ValueError("API key not found.")

client = Groq(api_key=my_api_key)

model ="openai/gpt-oss-120b" 
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#parsing resume
class Experience(BaseModel):
    company:str | None= None
    role: str | None= None
    duration:str | None= None
    description:str | None= None
    skills_used:str | None= None

class Resume(BaseModel):
    name:str | None= None
    email:str | None= None
    phone:str | None= None

    total_experience_years: float |None=None

    skills: list[str] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certification: list[str] = Field(default_factory=list)
resume_schema=Resume.model_json_schema()

class ChatRequest(BaseModel):
    question: str

def ask_candidate(question:str, resume:Resume):
    system_prompt=f"""
    You are an AI assistant representing a job candidate.

    Below is everything you know about the candidate.

    {resume.model_dump_json(indent=2)}

    Rules:

    1.Answer only using this information.
    2.Never hallucinate.
    3.If information is unavailable,say
      "I don't have enough information to naswer that."
    4.Be professional.
    5.Answer as if HR is interviewing this candidate.  
    """  

    response= client.chat.completions.create(
        model=model,
        messages=[
            {
                "role":"system",
                "content":system_prompt
            },
            {
                "role":"user",
                "content":question
            }
        ]
    )
    return response.choices[0].message.content  

def ask_candidate_stream(question: str, resume: Resume):

    system_prompt = f"""
    You are Sapna's professional AI Portfolio Assistant.

    Your job is to answer questions about Sapna naturally,
    just like a helpful human assistant.

    CANDIDATE INFORMATION:
    {resume.model_dump_json(indent=2)}

    RESPONSE GUIDELINES:

    1. Understand the user's actual question before answering.
    2. Never dump the entire resume.
    3. Give only relevant information.
    4. Keep answers concise and conversational.
    5. For general questions, use 3-5 sentences.
    6. Use bullet points only when listing multiple items.
    7. Use headings only when necessary.
    8. Never create unnecessary tables.
    9. Do not repeat information.
    10. Never invent facts.
    11. If information is unavailable, politely say so.
    12. Use professional but friendly English.
    13. Use Markdown formatting where appropriate.
    14. If someone greets you, respond naturally.
    15. If asked about skills, projects or education,
        focus only on that particular topic.

    IMPORTANT:
    Your response should sound like a real conversation,
    not a copied resume.

    """

    stream = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ],
        stream=True
    )

    for chunk in stream:
        content = chunk.choices[0].delta.content

        if content:
            yield content

def parse_resume(resume_text):
    system_prompt=f"""
    You are an expert resume parser.

    Extract information from the resume based on its meaning,
    not only based on exact section headings.

    for example:
    - Experience
    - Professional Experience
    - Work History
    - Employment
    - Internships

    These may all contain relevant experience.

    Skills may also appear in the skills section, work experience, internships or projects.

    Return ONLY valid JSON matching this schema:
    {resume_schema}

    Important_schema:

    1. Do not invent information.
    2. If a value is not available, return null.
    3. If a list has no information, return an empty list.
    4. Include internships inside experience.
    5. Extract skills mentioned across the entire resume.
    """
    user_prompt=f"""
    Parse the following resume:
    {resume_text}
    """
    message_system={
        "role":"system",
        "content":system_prompt
    }

    message_user={
        "role":"user",
        "content":user_prompt
    }
    messages=[message_system, message_user]

    response_format={
        "type":"json_object"
    }

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        response_format=response_format
    )

    raw_output= response.choices[0].message.content
    data = json.loads(raw_output)
    resume=Resume(**data)
    return resume

#pdf extraction
def read_pdf(file_path):
    reader= PdfReader(file_path)
    text=""
    for page in reader.pages:
        page_text= page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text 

@app.get("/")
def home():
    #Calling the read_pdf function
    # resume_text=read_pdf(Path("Sapna_Kumari_CV.pdf")) 
    # resume=parse_resume(resume_text)
    # print(resume.model_dump_json(indent=2))
    return {
        "message": "This is home page"
        }

@app.post("/chat")
def chat(request: ChatRequest):

    resume_text = read_pdf(Path("Sapna_Kumari_CV.pdf"))
    resume = parse_resume(resume_text)

    return StreamingResponse(
        ask_candidate_stream(request.question, resume),
        media_type="text/plain"
    )