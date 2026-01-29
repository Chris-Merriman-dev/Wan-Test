'''
Created By : Christian Merriman

Date : Created around 10/1/25

Purpose : I made this for fun and to learn. Automate the creation of longer sized wan 2.2 videos. Local LLM will select the topic for the video. It will then run through and create 
a flux .1 image to start with and then use that to create a longer form wan 2.2 video, by piecing the pieces together.

It has option for people to speak as well, but my system only has 16 gigs Vram, it runs too slow when I up the quality and with the low default 
quality, it doesnt turn out well. You will notice I have it remove parts of the voice videos, because it doesnt start out smooth. So we need to 
remove the start section, in order to piece it together. Just set to True, to test it out.

Make sure to set the global HEIGHT and WIDTH for the video size.

# Note I have color match on for wan video creation. It will make colors not always look the best. In future, i wont be using this.

You will need to update the COMFYUI directory to use the correct installtion paths.

IMPORTANT : You need to download RealESRGAN weights and place them in the weights directory. Look at the weights variable below to see which files are needed.

'''

### CHECK DURATION OF VIDEOS. DONT DOWNLOAD SUPER LONG ONES
import time

##### START OF APP #####
# We want to know how long it takes to load and process everything from start to finish.
app_start_time = time.time()  # Record the start time

import torch
from wan22_handler import Wan22_Handler
from video_handler import Video_Handler
from model_used import Ask_Model
from audio_creator import AudioCreator
import json
import re
import shutil
import os
import unicodedata
from py_real_esrgan.model import RealESRGAN
from PIL import Image
from tqdm import tqdm
import open_clip
from typing import Optional, List
import gc # Import the garbage collector


# 🔧 Configuration
COMFYUI_URL = "http://localhost:8188"
COMFYUI_DIRECTORY_OUTPUT = "C:\\Programming 1\\2025 New PC\\Python\\ComfyUI\\ComfyUI\\output"
#WORKFLOW_PATH = "video_wan2_2_14B_i2v_Q3_Lora_1_API.json"

#video_wan2_2_14B_i2v_Q3_Lora_1_ColorMatch_API
##WORKFLOW_PATH = "video_wan2_2_14B_i2v_Q3_Lora_1_ColorMatch_API.json"
#video_wan2_2_14B_i2v_Q6_Lora_1_ColorMatch_API
WORKFLOW_PATH = "video_wan2_2_14B_i2v_Q6_Lora_1_ColorMatch_API.json"

WORKFLOW_VOICE_PATH = "video_wan2_2_14B_s2v_1_API.json"

WORKFLOW_PATH_FLUX = "Flux_Schnell_Outline1_API.json"

WORKFLOW_IMAGE_TO_IMAGE_PATH = "video_wan2_2_14B_flf2v_1_IMAGE_TO_IMAGE_API.json"

DIRECTORY_OUTPUT = "saved_files"

UPSCALE_IMAGES = False  #if we will upscale images
IMAGE_COUNTER = 1
IMAGE_COUNTER_HIGH = 100000
MAIN_FILE_NAME = "Video_Normal"
MAIN_FILE_NAME_ENHANCED = "Video_Enhanced"
MAIN_FLUX_FILENAME = "Flux_img"

#WIDTH = 896
#HEIGHT = 512

#WIDTH = 1280
#HEIGHT = 720

WIDTH = 512
HEIGHT = 512

BATCH_SIZE = 1
FLUX_BATCH_SIZE = 5

#input path
COMFYUI_INPUT_PATH = "C:/Programming 1/2025 New PC/Python/ComfyUI/ComfyUI/input"

# ✅ Use absolute path for image
IMAGE_FILE = ""
SAVE_FILE_DIRECTORY = "PythonVideos"
TEMP1_DIRECTORY = "temp1"

VIDEO_FPS = 24

output_video_filename = "final_video_one.mp4"

torch.backends.cudnn.benchmark = True

# Updated weights dictionary with the new models
weights_dict = {
    2: 'weights/RealESRGAN_x2.pth',  # x2 scaling
    4: 'weights/RealESRGAN_x4.pth',  # x4 scaling
    8: 'weights/RealESRGAN_x8.pth',  # x4 scaling
    #43: 'weights/realesr-general-x4v3.pth'  # x4 scaling with optimized model (faster)
}

def upscale_image_with_progress(input_path: str, output_path: str, scale: int = 8, preserve_size: bool = True) -> str:
    """
    Upscales a single image using RealESRGAN with a progress bar.

    Parameters:
        input_path (str): Path to the input image.
        output_path (str): Path to save the upscaled image.
        scale (int): Upscaling factor (default is 4).
        preserve_size (bool): If True, resizes the upscaled image back to original dimensions.

    Returns:
        str: Absolute path to the saved upscaled image.
    """
    # Load image
    image = Image.open(input_path).convert("RGB")
    original_size = image.size

    # Initialize the RealESRGAN model with the selected scale factor
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = RealESRGAN(device, scale=scale)

    # Load weights based on scale
    if scale in weights_dict:
        model.load_weights(weights_dict[scale], download=True)
    else:
        raise ValueError(f"No weights defined for scale factor {scale}")

    # Simulate progress bar during upscaling
    with tqdm(total=100, desc="Upscaling", unit="%") as pbar:
        for _ in range(10):
            pbar.update(10)
        upscaled = model.predict(image)

    # Resize back to original size if requested
    if preserve_size:
        upscaled = upscaled.resize(original_size, Image.LANCZOS)

    # Save result
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    upscaled.save(output_path)

    absolute_path = os.path.abspath(output_path)
    print(f"Upscaled image saved to: {absolute_path}")
    return absolute_path

def copy_file_to_comfyui_input(source_file_path: str, comfyui_input_path: str) -> Optional[str]:
    """
    Copies a file from the source path to the ComfyUI input directory.
    The function will automatically overwrite any existing file with the same name.

    Args:
        source_file_path: The full path to the file to be copied.
        comfyui_input_path: The path to the ComfyUI input directory (the destination folder).

    Returns:
        The full path to the destination file if successful, otherwise None.
    """
    
    # Ensure the destination directory exists
    if not os.path.isdir(comfyui_input_path):
        print(f"❌ Error: Destination directory not found at '{comfyui_input_path}'")
        return None

    # Construct the full destination path for better logging/return
    destination_file_name = os.path.basename(source_file_path)
    destination_path = os.path.join(comfyui_input_path, destination_file_name)

    try:
        # Use copy2 to copy the file and preserve metadata (which includes overwriting)
        shutil.copy2(source_file_path, comfyui_input_path)
        print(f"✅ Successfully copied '{destination_file_name}' to '{comfyui_input_path}' (previous version overwritten).")
        return destination_path
        
    except FileNotFoundError:
        print(f"❌ Error: Source file not found at '{source_file_path}'")
        return None
    except Exception as e:
        print(f"❌ An error occurred during the copy operation: {e}")
        return None

def get_best_matching_image(image_paths: list, prompt: str, device: str = "cuda" if torch.cuda.is_available() else "cpu") -> str:
    """
    Compares a list of image paths against a prompt using OpenCLIP (ViT-L-14, b82k) and returns the best match.

    Parameters:
        image_paths (list): List of image file paths to compare.
        prompt (str): The prompt to compare against.
        device (str): Device to run inference on ("cuda" or "cpu").

    Returns:
        str: Path to the best-matching image.
    """
    # Load model and tokenizer
    model, _, preprocess = open_clip.create_model_and_transforms("ViT-L-14", pretrained="laion2b_s32b_b82k", device=device)
    tokenizer = open_clip.get_tokenizer("ViT-L-14")

    # Encode text
    with torch.no_grad():
        text_tokens = tokenizer([prompt])
        text_features = model.encode_text(text_tokens.to(device)).float()
        text_features /= text_features.norm(dim=-1, keepdim=True)

    # Track best match
    best_score = float("-inf")
    best_path = None

    for path in image_paths:
        try:
            image = Image.open(path).convert("RGB")
            image_input = preprocess(image).unsqueeze(0).to(device)

            with torch.no_grad():
                image_features = model.encode_image(image_input).float()
                image_features /= image_features.norm(dim=-1, keepdim=True)

                similarity = (image_features @ text_features.T).item()

            if similarity > best_score:
                best_score = similarity
                best_path = path
                print(f'New best path : {best_path}')

        except Exception as e:
            print(f"Error processing {path}: {e}")

    # --- 💡 MEMORY CLEANUP STEPS ADDED HERE ---
    
    # 1. Delete all model and tensor objects
    del model
    del preprocess
    del tokenizer
    del text_features # Delete the encoded text features tensor
    del text_tokens
    
    # 2. Free cached CUDA memory (Most Critical Step for GPU)
    if device == "cuda" and torch.cuda.is_available():
        torch.cuda.empty_cache()
        print("CUDA memory cache cleared.")
    
    # 3. Run Python garbage collector (Good practice)
    gc.collect()
    
    # -------------------------------------------

    return best_path

def sanitize_prompt(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    replacements = {
        '“': '"', '”': '"',
        '‘': "'", '’': "'",
        '–': '-', '—': '--',
        '\u00A0': ' ',
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    return text

def generate_scene_description_numprompts():

    prompt = f"""Please provide a JSON response with a single, creative scene description. The scene should be visually rich, immersive, and filled with emotion or unexpected twists. The description should include:

        1. "initial_summary" — A one-sentence, vivid, and imaginative description of the scene.
        2. "num_prompts" — A number between 2 and 6, representing the number of unique variations or imaginative takes you want for this scene.

        The JSON should look like this:

        {{
        "initial_summary": "A lone astronaut stands on a distant planet, gazing at the alien sunrise as strange creatures move in the distance, their silhouettes glowing under the twin suns.",
        "num_prompts": 4
        }}

        Please generate one creative and detailed scene idea with its respective prompt count (between 2 and 6). Focus on imaginative details and unexpected twists. ONLY RETURN THE JSON FILE. NO EXPLANATION OR ANYTHING ELSE.
        """

        
    response = Ask_Model().ask_model(prompt)
    ##response = Ask_Model().ask_model_GPT(prompt)

    # Debug: Print the raw response to understand its format
    #print("Raw response:", response)

    # If response is a string (JSON format), parse it into a Python object (a dictionary)
    if isinstance(response, str):
        try:
            response = json.loads(response)  # Convert JSON string to Python dictionary
        except json.JSONDecodeError:
            raise ValueError("Response from the model is not valid JSON")

    # Debug: Check the type of the response
    print("Response type after parsing:", type(response))

    # Extract the values (initial_summary and num_prompts)
    if isinstance(response, dict):
        initial_summary = response.get("initial_summary")
        num_prompts = response.get("num_prompts")

        #return results
        return [initial_summary, num_prompts]
    else:
        raise ValueError("Response is not a dictionary as expected")
    

def generate_action_description(initial_summary, num_prompts):
    prompt = f"""
    Write exactly {num_prompts} short, descriptive action beats that follow this scene summary: "{initial_summary}"

    **Each beat must be one simple sentence.**
    **IMPORTANT:** Do not use lengthy descriptions. Focus only on the main physical action.
    
    Every sentence must clearly state who is doing what, and to what. Avoid vague pronouns like "it" or "they" — always name the subject (e.g., "The woman," "John," or "The bird").
    
    Format the output as a numbered list. Do not repeat the summary or include any extra text.

    Example:
    1. The man puts the carrot into his mouth.
    2. He bites down on the carrot.
    3. He begins to choke on the carrot.
    4. He collapses onto the forest floor.
    """ 

    response = Ask_Model().ask_model(prompt)
    lines = [line.strip() for line in response.strip().split('\n') if line.strip().startswith(tuple(str(i+1) for i in range(num_prompts)))]
    return lines[:num_prompts]

def generate_flux_schnell_prompt_json(user_request, action_description):
    # CRITICAL: We only use the very first action step (index 0) 
    # to set up the initial image so the video starts smoothly.
    first_action_step = action_description[0] if action_description else ""

    prompt = f"""
    You are a Flux Schnell prompt engineer. Your task is to create the single, vivid, stylish prompt necessary to generate the initial starting image for a video sequence.

    **MANDATORY INSTRUCTION:** The prompt you generate **MUST** combine the core concept from the **User request** and the visual scene established by the **First Action Step**. The generated prompt should describe the scene *just before* the action in the First Action Step begins.

    If no scene location is described, you are to come up with one. Do not provide too many details and make it over complicated.

    Very important to do: if faces are present, make sure they're clear, expressive, and looking at the camera view.

    User request (Core Subject/Theme): "{user_request}"
    First Action Step (Initial Visual Setup): "{first_action_step}"

    Output only the single Flux Schnell prompt.
    """

    # Note: Assuming Ask_Model().ask_model(prompt) correctly returns the LLM's response.
    # I am keeping the Ask_Model() call as you provided it.
    flux_prompt = Ask_Model().ask_model(prompt)

    return json.dumps({
        "user_request": user_request,
        "first_action_step": first_action_step,
        "flux_schnell_prompt": flux_prompt.strip()
    }, indent=4)


def build_prompt_text5_B(initial_summary: str, action_description: list, num_prompts: int) -> str:
    # Format the action_description list into a numbered block
    action_block = "\n".join([f"{i+1}. {step}" for i, step in enumerate(action_description)])

    return (
        "You are a prompt generator for WAN 2.2 14B I2V and a voice script generator for Llama 3.1 8b text-to-audio.\n"
        "Given a summary of the initial image and a desired sequence of actions, "
        "generate a sequence of positive, cinematic prompts and, where relevant, short dialogue (voice) lines that follow logically.\n"
        
        # 🔑 CRITICAL CONSISTENCY CONSTRAINT (MOTION) - Kept for flow
        "**CRITICAL CONSISTENCY RULE (MOTION):** Each prompt must describe a scene that flows smoothly and logically from the previous one. Maintain visual elements (like characters, objects, and the background) and **ensure motion is continuous**. DO NOT introduce abrupt shifts in camera angle, lighting, character position, or motion.\n"
        
        # 🗣️ VOICE/AUDIO CONSTRAINT (CONDITIONAL) 
        "**VOICE/AUDIO CONSTRAINT (CONDITIONAL):**\n"
        "1. Analyze the **Desired action steps** for each corresponding step. If the action implies or explicitly mentions speech or dialogue, you **MUST** generate an appropriate line of text for the **'voice'** field.\n"
        "2. The generated 'voice' text must be written in **English**, and must be **6 words or under** (for the sub-4 second audio constraint).\n"
        "3. It must be spoken by the person in the scene and it must be added to the prompt. Example: She speaks to the camera.\n"
        
        # 🎙️ SPEAKER GENDER CONSTRAINT
        "**SPEAKER GENDER CONSTRAINT (SX):**\n"
        "1. If the **'voice'** field is **NOT** empty, you **MUST** determine the speaker's gender based on the surrounding scene/action and set the **'sx'** field to either **'M' (Male)** or **'F' (Female)**.\n"
        "2. If the **'voice'** field **IS** an empty string (`\"\"`), the **'sx'** field **MUST** also be an **empty string (`\"\"`)**.\n"
        
        # 📝 THE FINAL, CRITICAL JSON FORMAT UPDATE
        "Return exactly {num_prompts} prompts in a JSON array like this. **THIS FORMAT MUST BE FOLLOWED EXACTLY:**\n"
        
        "**[***MANDATE 1: CAMERA LOOK***]** If a prompt contains a person, the prompt text **MUST** end with the phrase: '...looks directly forward at the camera.'\n"
        "**[***MANDATE 2: SPEAKING ACTION***]** If 'voice' is NOT empty, the prompt text **MUST** also contain a speaking action (e.g., 'Lyra speaks softly').\n"
        
        '[{"step": 1, "prompt": "...", "voice": "...", "sx": "..."}, {"step": 2, "prompt": "...", "voice": "...", "sx": "..."}, ...]\n'
        
        "Do not invent people or beings unless they are clearly part of the scene.\n"
        "Prompts should reflect the original scene realistically. Do not add characters or elements that are not implied by the initial summary or action steps.\n"
        "Do not include any explanation, headers, or extra text — only the JSON.\n\n"
        f"Initial image summary: {initial_summary}\n"
        f"Desired action steps:\n{action_block}\n"
        f"Number of prompts: {num_prompts}"
    )

#this will just add He speaks as.. or She speaks as.. where needed
def add_speak_to_prompt(prompts):
    # setup new prompts with the speaking
    new_prompts = []
    for prompt in prompts:
        # Check if voice and gender (sx) are set
        if prompt['sx'] and prompt['voice']: 
            
            # --- THE FIX: Use .copy() to ensure 'p' is a brand new dictionary ---
            p = prompt.copy() 
            # ------------------------------------------------------------------
            
            if p['sx'].upper() == 'F':
                p['prompt'] = "She speaks as.." + p['prompt']
            else:
                p['prompt'] = "He speaks as.." + p['prompt']
                
            new_prompts.append(p)
        else:
            # If no speaking action, just copy the original prompt dictionary
            new_prompts.append(prompt.copy()) 

    return new_prompts


def get_prompts(initial_summary: str, action_description: str, num_prompts: int, save_to: str = None) -> list:
    prompt_text = build_prompt_text5_B(initial_summary, action_description, num_prompts)
    json_response = Ask_Model().ask_model(prompt_text)

    # Log prompt and raw response
    print("Prompt sent to model:\n", prompt_text)
    print("\nRaw model response:\n", json_response)

    # Sanitize Unicode characters
    cleaned_response = sanitize_prompt(json_response)

    # Try to extract and parse JSON array with multiple objects
    match = re.search(r"\[\s*{.*?}(?:\s*,\s*{.*?})*\s*\]", cleaned_response, re.DOTALL)

    if match:
        try:
            prompts = json.loads(match.group())
            print("\nParsed prompts:\n", json.dumps(prompts, indent=4))

            if save_to:
                with open(save_to, "w") as f:
                    json.dump(prompts, f, indent=4)

            return prompts

        except json.JSONDecodeError:
            print("\nCleaned response was still not valid JSON:")
            print(match.group())
            return []
    else:
        print("\nNo JSON array found in model response:")
        print(cleaned_response)
        with open("wan_prompts_error.log", "w") as f:
            f.write(cleaned_response)
        return []


#creates a new directory for our new workflows
def create_directory(directory : str):
    save_directory = ""
    main_direct = f"{directory}"

    # Ensure the main directory exists
    os.makedirs(main_direct, exist_ok=True)

    # Start checking from 0 upwards
    i = 0
    while True:
        new_dir_path = os.path.join(main_direct, str(i))
        if not os.path.exists(new_dir_path):
            os.makedirs(new_dir_path)
            print(f"Created directory: {new_dir_path}")
            new_dir_path = new_dir_path
            #update save directory
            save_directory = os.path.join(main_direct, str(i))
            break
        i += 1

    return [save_directory, i]

def create_firstimage_to_lastimage_video(start_frame, end_frame, image_reference, directory_num) -> str:
    # 1. DECLARE GLOBAL access (REQUIRED to modify the global variable)
    global IMAGE_COUNTER_HIGH

    video_path = ""

    #init wan var
    #increase image counter by some impossible number so it wont conflict
    IMAGE_COUNTER_HIGH = IMAGE_COUNTER_HIGH + 1
    wan_handler = Wan22_Handler(IMAGE_COUNTER + IMAGE_COUNTER_HIGH, 
                                MAIN_FILE_NAME,
                                MAIN_FILE_NAME_ENHANCED,
                                WIDTH, 
                                HEIGHT, 
                                BATCH_SIZE, 
                                start_frame, 
                                SAVE_FILE_DIRECTORY, 
                                image_reference)
    
    #get workflow and update it
    wan_handler.open_workflow(WORKFLOW_IMAGE_TO_IMAGE_PATH)

    #make our directory for this
    wan_handler.create_directories(str(directory_num))

    #create our prompt that does nothing
    positive_prompt = f"""A hyper-smooth, micro-movement cinematic transition. The camera executes a slow, deliberate 1-second dolly move, maintaining perfect visual consistency and color grading with the input image, resolving any previous motion artifacts. Seamless, short clip, high quality."""

    #now update the workflow
    wan_handler.update_workflow_for_firstimage_to_lastimage(last_image_file= end_frame, positive_prompt= positive_prompt)         

    #now wrap and send
    wan_handler.send_wrapped_workflow()

    #now wait for response
    video_path = wan_handler.track_response()

    return video_path

#this will clean up the start of the video with audio
def fix_video_with_audio_start(image_used, video_path, image_reference, directory_num) -> str:
    start_time = .1
    #get a good start frame for this video : 
    #fileout = Video_Handler().save_frame_at_time(video_path, 'start1.png', start_time)

    #now cut the video to create a new one
    temp_video = "temp_video.mp4"
    Video_Handler().create_video_at_time(start_time, video_path, temp_video)

    #now get the start frame of this video
    new_video_startframe = "temp_frame1.png"
    frame_location = Video_Handler().get_first_frame(temp_video, new_video_startframe)

    #now we need to make a gap video to connect our previous video to our voice video
    #image used is the end of our last video and frame location is the saved location for the start of our new voice video
    new_video = create_firstimage_to_lastimage_video(image_used, frame_location, image_reference, directory_num)

    final_filename = "fixed_video.mp4"

    #create directory for the fixed video. So we dont overwrite any other ones
    direct, direct_num = create_directory(os.path.join(COMFYUI_DIRECTORY_OUTPUT, SAVE_FILE_DIRECTORY, str(directory_num)))

    final_filename = os.path.join(direct, final_filename)

    #now combine the new_video and temp_video
    Video_Handler().concat_videos([new_video, temp_video], final_filename, fps=VIDEO_FPS)

    return final_filename

#run the prompts and return a list of videos created
def run_prompts_with_audio(prompts : list, image_used)-> list:
    all_video_paths = []

    #create our directory and returns it with our number of the name
    if len(prompts) > 0:
        directory, directory_num = create_directory(os.path.join(COMFYUI_DIRECTORY_OUTPUT,SAVE_FILE_DIRECTORY))

    if directory == "":
        print('Error! No new directory created!')
        return all_video_paths
    
    #set first image to use
    #image_used = IMAGE_FILE

    image_reference = image_used

    #now go through prompts and create
    for i, prompt in enumerate(prompts):
        positive_prompt = prompt["prompt"]
        text_to_voice = prompt["voice"]
        sex = prompt["sx"]

        #handle no voice audio
        if text_to_voice == "" or sex == "":
            #init wan var
            wan_handler = Wan22_Handler(IMAGE_COUNTER + i, 
                                        MAIN_FILE_NAME,
                                        MAIN_FILE_NAME_ENHANCED,
                                        WIDTH, 
                                        HEIGHT, 
                                        BATCH_SIZE, 
                                        image_used, 
                                        SAVE_FILE_DIRECTORY, 
                                        image_reference)
            
            #get workflow and update it
            wan_handler.open_workflow(WORKFLOW_PATH)

            #make our directory for this
            wan_handler.create_directories(str(directory_num))

            wan_handler.update_workflow(positive_prompt=positive_prompt)        

            #now wrap and send
            wan_handler.send_wrapped_workflow()

            #now wait for response
            video_path = wan_handler.track_response()

            #now lets restart our server to free ram
            
            #setup for the second frame
            if video_path != "":
                #add to list
                all_video_paths.append(video_path)

                last_frame_filename = "temp_last_frame1.png"
                #get the last frame image
                last_frame_filename_location = Video_Handler().get_last_frame(video_path, last_frame_filename)

                if last_frame_filename_location == "":
                    print('Error! No last frame found!')
                    break
                
                if UPSCALE_IMAGES:
                    #upscale last frame and setup for next loop
                    image_used = upscale_image_with_progress(last_frame_filename_location, os.path.join(TEMP1_DIRECTORY,f'temp_upscale{i}.png'))

                    print(f'Upscaled : {last_frame_filename_location} x8 to : {image_used}')
                else:
                    #setup image for next loop (NON UPSCALE)
                    image_used = last_frame_filename_location
        
        #Handles text to audio
        else:
            #lets create the audio file

            #setup variables
            temp_audio_filename = "tempaudio.mp3"
            if sex.upper() == "F":
                voice_to_use = 'en_female_emotional'
            else:
                voice_to_use = 'en_uk_003'

            running = True
            
            #this will keep trying, incase issues connecting to server and creating voice
            while running:
                try:
                    #now create audio
                    AudioCreator().create_audio_mp3(text_to_voice, voice_to_use, temp_audio_filename) 
                    running = False
                except:
                    print('Error doing text to voice. Will retry.')
                    time.sleep(1)

            
            #copy the mp3 file to input directory
            copy_file_to_comfyui_input(temp_audio_filename, COMFYUI_INPUT_PATH)

            #init wan var
            wan_handler = Wan22_Handler(IMAGE_COUNTER + i, 
                                        MAIN_FILE_NAME,
                                        MAIN_FILE_NAME_ENHANCED,
                                        WIDTH, 
                                        HEIGHT, 
                                        BATCH_SIZE, 
                                        image_used, 
                                        SAVE_FILE_DIRECTORY, 
                                        image_reference)
            
            #WORKFLOW_VOICE_PATH
            #get workflow and update it
            wan_handler.open_workflow(WORKFLOW_VOICE_PATH)

            #make our directory for this
            wan_handler.create_directories(str(directory_num))

            wan_handler.update_workflow_for_voice(positive_prompt=positive_prompt, audio_file=temp_audio_filename)        

            #now wrap and send
            wan_handler.send_wrapped_workflow()

            #now wait for response
            video_path = wan_handler.track_response(with_audio=True)

            #setup for the second frame
            if video_path != "":
                #fix the video start
                video_path = fix_video_with_audio_start(image_used, video_path, image_reference, directory_num)

                if video_path != "":

                    #add to list
                    all_video_paths.append(video_path)

                    last_frame_filename = "temp_last_frame1.png"
                    #get the last frame image
                    last_frame_filename_location = Video_Handler().get_last_frame(video_path, last_frame_filename)

                    if last_frame_filename_location == "":
                        print('Error! No last frame found!')
                        break
                    
                    if UPSCALE_IMAGES:
                        #upscale last frame and setup for next loop
                        image_used = upscale_image_with_progress(last_frame_filename_location, os.path.join(TEMP1_DIRECTORY,f'temp_upscale{i}.png'))

                        print(f'Upscaled : {last_frame_filename_location} x8 to : {image_used}')
                    else:
                        #setup image for next loop (NON UPSCALE)
                        image_used = last_frame_filename_location

    return all_video_paths


#run the prompts and return a list of videos created
def run_prompts(prompts : list, image_used)-> list:
    all_video_paths = []

    #create our directory and returns it with our number of the name
    if len(prompts) > 0:
        directory, directory_num = create_directory(os.path.join(COMFYUI_DIRECTORY_OUTPUT,SAVE_FILE_DIRECTORY))
    ##LOOK UP## It didnt create directory it had no value at all!
    if directory == "":
        print('Error! No new directory created!')
        return all_video_paths
    
    #set first image to use
    #image_used = IMAGE_FILE

    image_reference = image_used

    #now go through prompts and create
    for i, prompt in enumerate(prompts):
        positive_prompt = prompt["prompt"]
        #init wan var
        wan_handler = Wan22_Handler(IMAGE_COUNTER + i, 
                                    MAIN_FILE_NAME,
                                    MAIN_FILE_NAME_ENHANCED,
                                    WIDTH, 
                                    HEIGHT, 
                                    BATCH_SIZE, 
                                    image_used, 
                                    SAVE_FILE_DIRECTORY, 
                                    image_reference)
        
        #get workflow and update it
        wan_handler.open_workflow(WORKFLOW_PATH)

        #make our directory for this
        wan_handler.create_directories(str(directory_num))

        wan_handler.update_workflow(positive_prompt=positive_prompt)        

        #now wrap and send
        wan_handler.send_wrapped_workflow()

        #now wait for response
        video_path = wan_handler.track_response()

        #now lets restart our server to free ram
        
        #setup for the second frame
        if video_path != "":
            #add to list
            all_video_paths.append(video_path)

            last_frame_filename = "temp_last_frame1.png"
            #get the last frame image
            last_frame_filename_location = Video_Handler().get_last_frame(video_path, last_frame_filename)

            if last_frame_filename_location == "":
                print('Error! No last frame found!')
                break
            
            if UPSCALE_IMAGES:
                #upscale last frame and setup for next loop
                image_used = upscale_image_with_progress(last_frame_filename_location, os.path.join(TEMP1_DIRECTORY,f'temp_upscale{i}.png'))

                print(f'Upscaled : {last_frame_filename_location} x8 to : {image_used}')
            else:
                #setup image for next loop (NON UPSCALE)
                image_used = last_frame_filename_location
                

    return all_video_paths

def get_flux_prompt(initial_summary : str, action_description : str):
    image_prompt = generate_flux_schnell_prompt_json(initial_summary, action_description)

    # Convert to dictionary
    data = json.loads(image_prompt)

    # Optional: remove extra quotes around the prompt
    data["flux_schnell_prompt"] = data["flux_schnell_prompt"].strip('"')

    print(json.dumps(data, indent=4))

    #save prompt
    with open("flux_prompt.json", "w") as f:
        json.dump(data, f, indent=4)

    # Access the prompt
    flux_prompt = data["flux_schnell_prompt"]

    return flux_prompt

def create_fluxschnell_images(prompt : str, filename):
    all_images = []

    #create our directory and returns it with our number of the name
    if prompt != "":
        directory, directory_num = create_directory(os.path.join(COMFYUI_DIRECTORY_OUTPUT,SAVE_FILE_DIRECTORY))
    else:
        print("Error! No flux positive prompt sent in!")
        return all_images

    if directory == "":
        print('Error! No new directory created!')
        return all_images
    
    #set first image to use
    image_used = IMAGE_FILE

    #init wan var
    wan_handler = Wan22_Handler(IMAGE_COUNTER, 
                                filename,
                                f"{filename}_enchanced_",
                                WIDTH, 
                                HEIGHT, 
                                FLUX_BATCH_SIZE, 
                                image_used, 
                                SAVE_FILE_DIRECTORY,
                                IMAGE_FILE)
    
    #get workflow and update it
    wan_handler.open_workflow(WORKFLOW_PATH_FLUX)

    #make our directory for this
    wan_handler.create_directories(str(directory_num))

    wan_handler.update_workflow_fluxschnell(positive_prompt=prompt)        

    #now wrap and send
    wan_handler.send_wrapped_workflow()

    #now wait for response
    all_images = wan_handler.track_image_response()

    return all_images

def run_app_by_amount(run_times : int, has_speech : bool):
    
    for i in range(run_times):

        try:
            initial_summary, num_prompts = generate_scene_description_numprompts()
            if num_prompts < 2 or num_prompts > 6:
                num_prompts = 4
        except Exception as e:
            print(f'Error on generate_scene_description_numprompts! {e}')
            continue

        action_description = generate_action_description(initial_summary, num_prompts)

        #get our flux prompt for the image
        flux_prompt = get_flux_prompt(initial_summary, action_description[0])

        print(f'\n{flux_prompt}')

        #get our wan 2.2 prompts
        prompts = get_prompts(initial_summary, action_description, num_prompts)

        #update prompts to add speaks to them
        #prompts = add_speak_to_prompt(prompts)

        #shutdown the Ollama LLM
        Ask_Model().close_model()

        all_images = create_fluxschnell_images(f'Realistic photograph of {flux_prompt}', MAIN_FLUX_FILENAME)

        if len(all_images) > 0:
            #image_used = all_images[0]
            image_used = get_best_matching_image(all_images, flux_prompt)

            if image_used == "":
                print('Error! No image for best match!')
                quit()

            
        else:
            print('Error! No Images returned!!')
            quit()
        
        #run prompts and create all videos
        #all_videos = run_prompts(prompts, image_used)

        #if i == 0 :
        #    has_speech = True
        #else:
        #    has_speech = False

        #if we enabled speech, then lets run video for it
        if has_speech:
            #update prompts to add speaks to them
            prompts = add_speak_to_prompt(prompts)
            #run prompts and create all videos
            all_videos = run_prompts_with_audio(prompts, image_used)
        #no speech added
        else:
            #run prompts and create all videos
            all_videos = run_prompts(prompts, image_used)

        #now combine videos and save it
        if len(all_videos) > 0:
            #create our directory
            saved_directory, directory_num = create_directory(DIRECTORY_OUTPUT)
            #Video_Handler().concat_videos(all_videos, output_video_filename, fps=VIDEO_FPS)
            Video_Handler().concat_videos(all_videos, os.path.join(saved_directory, output_video_filename), fps=VIDEO_FPS)
            print(f'\n\nFinal file saved : {output_video_filename}')
        else:
            print('Error! No video paths found! Can not concat new video!')

if __name__  == "__main__":

    run_app_by_amount(1, False)

    ##### END OF APP #####
    app_end_time = time.time()  # Record the end time
    app_elapsed_time = app_end_time - app_start_time
    #print(f"Total transcription time: {app_elapsed_time:.2f} seconds.")
    # Convert the elapsed time to a more readable hours:minutes:seconds format
    hours = int(app_elapsed_time // 3600)
    minutes = int((app_elapsed_time % 3600) // 60)
    seconds = app_elapsed_time % 60        
    print(f"Total transcription time: {hours:02d}h {minutes:02d}m {seconds:.2f}s")