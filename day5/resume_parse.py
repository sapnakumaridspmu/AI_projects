import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq  
from pydantic import BaseModel, Field
import time

load_dotenv()
my_api_key = os.getenv("GROQ_API_KEY")

if not my_api_key:
    raise ValueError("API key not found.")

client = Groq(api_key=my_api_key)
model ="openai/gpt-oss-120b"  

job_description="""
Description
Build sponsored conversational shopping experiences powered by large language models — customer-facing functionality that reaches hundreds of millions of Amazon shoppers worldwide. You'll design and deliver large-scale, low-latency distributed systems and ML infrastructure that shape how businesses connect with customers through conversational AI in advertising.
The Conversational Ad Experiences (CAX) team within Sponsored Products and Brands (SPB) focuses on LLM-powered sponsored shopping experiences that help merchants, retail vendors, and brand owners grow incremental sales through native product advertising. The team is working on multiple industry-first projects — ambiguous, challenging, and high-impact. You'll partner with the science team to bring LLM models into production and contribute to LLMOps, and build the data processing pipelines that power it all. These are greenfield problems where you'll help shape the technical approach as the product grows.
Key job responsibilities
- Design and develop conversational ad experiences on the Search page, delivering customer-facing features end to end from design through production
- Build large-scale, low-latency distributed systems and ML infrastructure that power LLM-driven advertising experiences in production
- Partner with the science team to bring LLM models into production and contribute to LLMOps — supporting how models are deployed, monitored, and improved
- Develop new approaches to conversational AI and natural language interactions in advertising, evaluating emerging technologies and bringing them into production
- Collaborate across engineering, science, and product teams to integrate AI-driven solutions across the advertising ecosystem
- Design and operate scalable systems that deliver personalized ad experiences to hundreds of millions of shoppers
- Participate in design and code reviews, mentor peers, and help raise the engineering quality bar across the team
Basic Qualifications
- 3+ years of non-internship professional software development experience
- 2+ years of non-internship design or architecture (design patterns, reliability and scaling) of new and existing systems experience
- 1+ years of software development engineer or related occupational experience
- 1+ years of designing and developing large-scale, multi-tiered, multi-threaded, embedded or distributed software applications, tools, systems, and services using: C#, C++, Java, or Perl experience
- 1+ years of Object Oriented Design experience
- Experience programming with at least one software programming language
Preferred Qualifications
- 3+ years of full software development life cycle, including coding standards, code reviews, source control management, build processes, testing, and operations experience
- Bachelor's degree in computer science or equivalent
"""

class JobD(BaseModel):
    role:str
    required_skills:list[str]
    preferred_skills:list[str]
    minimum_experience:float | None
    education_requirements:list[str]
    responsibilities: list[str]

jobd_schema= JobD.model_json_schema()

system_prompt = f"""
You are an expert HR assistent.
You job is to analyze job description and etract structured information from them.

Return ONLY valid JSON matching this schema:
{jobd_schema}
Important:
Do NOT return the schema itself.
DO Not return fields like "properties", "title" or "type".
Fill the schema with actual information extracted from the job description.

If minimum experience is not mentioned, retuen null.
If inforation for a list is missing, retuen an empty list.
Do not invent information.
"""

user_prompt=f"""
Analyze the following job description:
{job_description}
"""

message_system={
    "role":"system",
    "content":system_prompt
}
message_user={
    "role":"user",
    "content":user_prompt
}

response_format={
    "type":"json_object"
}

messages = [message_system, message_user]

response = client.chat.completions.create(model=model, messages=messages, response_format=response_format)

answer = response.choices[0].message.content

raw_json=answer

#isko padhte kaise h
import json
job_data=json.loads(raw_json)
job=JobD(**job_data)

print(job.minimum_experience)
print(job.education_requirements)

####Parse real
class MatchResult(BaseModel):
    score:float
    details:dict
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
def final_score(job,resume):
    match_schema=MatchResult.model_json_schema()
    prompt=f"""
    You are an HR recruiter.

    Compare the candidate's resume with the job description. 

    JOB DESCRIPTION:
    {job.model_dump_json(indent=2)}

    CANDIDATE RESUME:
    {resume.model_dump_json(indent=2)}
    Return JSON matching this schema:

    {match_schema}

    Give me:
    1.Candidate name
    2.Matching skills
    3.Missing important skills
    4.Whether experience requirement is met
    5.Overall match percentage from 0 to 100
    6. A short final verdict

    Keep the response concise and easy to read.
    """           
    message = {
    "role": "user",
    "content": prompt
    }
    messages = [message]

    response_format={
        "type":"json_object"
    }

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        response_format=response_format
    )
    
    data=json.loads(response.choices[0].message.content)
    return MatchResult(**data)
  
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


from pypdf import PdfReader
from docx import Document

def read_pdf(file_path):
    reader= PdfReader(file_path)
    text=""
    for page in reader.pages:
        page_text= page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text 

def read_docx(file_path):
    document= Document(file_path)
    text=""
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            text += paragraph.text + "\n"

    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    text += cell.text + "\n"        
    return text                

def read_resume(file_path):
    if file_path.suffix.lower()== ".pdf":
        return read_pdf(file_path)
    elif file_path.suffix.lower()==".docx":
        return read_docx(file_path)
    else:
        return None

# lets do it now
resume_folder= Path('resumes')
all_results=[]
if not resume_folder.exists():
    raise FileNotFoundError("Resumes folder not found")
for file_path in resume_folder.iterdir():
    if file_path.suffix.lower() not in [".pdf",".docx"]:
            continue
    print("\nProcessing:", file_path.name)
    resume_text = read_resume(file_path)
    parsed_resume= parse_resume(resume_text) #LLM call1
    time.sleep(5)
    result=final_score(job, parsed_resume) #LLM call2
    time.sleep(5)
    print("Score:", result.score)
    all_results.append({
        "name": parsed_resume.name,
        "score": result.score,
        "details": result.details
    })

all_results.sort(
    key=lambda candidate: candidate["score"],
    reverse=True
)

top_2= all_results[:2] 
worst_2= all_results[-2:]

print("TOP 2 CANDIDATES")
for candidate in top_2:
    print(
        candidate["name"],
        "-",
        candidate["score"],
        "%"
    )
    print(candidate["details"])

print("LOWEST 2 CANDIDATES")
for candidate in worst_2:
    print(
        candidate["name"],
        "-",
        candidate["score"],
        "%"
    )    
    print(candidate["details"])