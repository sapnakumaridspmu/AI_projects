import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq  

load_dotenv()
my_api_key = os.getenv("GROQ_API_KEY")

if not my_api_key:
    raise ValueError("API key not found.")

client = Groq(api_key=my_api_key)

model ="openai/gpt-oss-120b"    
role="user"
# 3 prompts
prompt1="Hi"
prompt2="Explain time travel in Details"
prompt3="Write a 300 words essay on Machine learning"

prompts=[prompt1, prompt2, prompt3]
for prompt in prompts:
    message={
    "role": role,
    "content": prompt
    }
    messages = [message]
    response = client.chat.completions.create(model=model,messages=messages, max_tokens=5000)
    usage = response.usage
    print(f"Prompt: {prompt}--> your tokens: {usage.prompt_tokens} cpmletion_tokens : {usage.completion_tokens} total_tokens : {usage.total_tokens} Finish Reasons: {response.choices[0].finish_reason}")

# prompt="Do you know Shraddha kapoor"
# message={
#     "role": role,
#     "content": prompt
# }

# messages = [message]

# response = client.chat.completions.create(model=model, messages=messages)
# print(response)

# print("#############################")

# answer = response.choices[0].message.content
# print(answer)