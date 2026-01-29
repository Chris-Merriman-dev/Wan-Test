'''
Created By : Christian Merriman
'''
import requests

#stores local models to use
ollama_crew = "ollama/llama3.1:8b"
ollama_normal = "llama3.1:8b"
gemma = "gemma3:12b"
deepseek_uncensored_crew = "ollama/huihui_ai/deepseek-r1-abliterated:14b"
deepseek_uncensored_normal = "huihui_ai/deepseek-r1-abliterated:14b"
gpt_local = "gpt-oss:20b"

model_used_crew = ollama_crew
model_used_normal = ollama_normal

import random

class Ask_Model():
    def __init__(self):
        pass

    def close_model(self):
        response = Ask_Model().ask_model("hi", keep_alive=0)

    def ask_model(self, prompt, temperature=0.8, keep_alive = 0, system_instructions = ""):

        # Set your preferred values for the randomness
        random_temperature = 1.15
        random_top_k = 0
        random_top_p = 0.95
        random_repeat_penalty = 1.15

        # 1. Generate a large, random integer for the seed
        # Using a 64-bit integer range (up to 2^64) is usually safe for LLM seeds
        random_seed = random.randint(1, 18446744073709551615)

        url = "http://localhost:11434/api/generate"
        data = {
            "model": ollama_normal,
            "prompt": prompt,
            "system" : system_instructions,
            "stream": False,
            "keep_alive" : keep_alive,
            #// --- CORRECTED SECTION: ALL SAMPLING PARAMETERS ARE INSIDE 'options' ---
            "options": {
                #// NOTE: temperature should also be nested for maximum compatibility
                "temperature": random_temperature, 
                "seed" : random_seed,
                #"top_k": random_top_k, 
                #"top_p": random_top_p,
                "repeat_penalty": random_repeat_penalty 
            }
        }

        response = requests.post(url, json=data)

        #self.unload_model()

        return response.json()['response']
    
  
    def unload_model(self):
        url = f"""http://localhost:11434/api/generate -d '{{"{ollama_normal}": "MODELNAME", "keep_alive": 0}}'"""

        response = requests.post(url)

    

    def ask_model_GPT(self, prompt):

        url = "http://localhost:11434/api/generate"
        data = {
            "model": gpt_local, # 
            "messages": [
                {
                    "role": "user",
                    "content": (
                        {prompt}
                    ),
                },
            ],
            # Tell the model to produce a JSON object
            "response_format": {"type": "json_object"},
        }

        response = requests.post(url, json=data)
        return response.json()['response']