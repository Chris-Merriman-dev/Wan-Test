'''
Created By : Christian Merriman
'''
from moviepy import *
from PIL import Image
import numpy as np
import os
import shutil

COMFYUI_DIRECTORY_INPUT = "C:\\Programming 1\\2025 New PC\\Python\\ComfyUI\\ComfyUI\\input"

class Video_Handler():

    def __init__(self):
        pass
    
    def save_frame_at_time(self, video_file: str, output_image: str, time_sec: float):
        """
        Extracts a frame from a video at the given time and saves it as an image.

        Args:
            video_file (str): Path to the input video file (.mp4, etc.)
            output_image (str): Path where the image will be saved (e.g. 'frame.jpg')
            time_sec (float): Time in seconds to capture the frame
        """
        # Load the video
        with VideoFileClip(video_file) as clip:
            # Get the frame (returns a numpy array)
            frame = clip.get_frame(time_sec)
            # Save the frame as an image
            from PIL import Image
            Image.fromarray(frame).save(output_image)
            print(f"Saved frame at {time_sec}s to {output_image}")

    #gets and saves the first frame of the video
    def get_first_frame(self, input_filename, output_filename) -> str:
        try:
            # Load your video
            clip = VideoFileClip(input_filename)

            # Use iter_frames to get the last frame
            last_frame = None
            for frame in clip.iter_frames():
                first_frame = frame
                break
            
            if first_frame is not None:
                # Convert the frame (NumPy array) to an image and save it
                image = Image.fromarray(first_frame)
                image.save(output_filename)

                # Close the clip to release resources
                clip.close()

                # save the full absolute path
                saved_path =  os.path.abspath(output_filename)

                # Copy to COMFYUI input directory
                shutil.copy(saved_path, COMFYUI_DIRECTORY_INPUT)

                # Return the new path inside COMFYUI directory
                return os.path.join(COMFYUI_DIRECTORY_INPUT, os.path.basename(output_filename))
            else:
                print("No frames found in video.")
                return ""

        except Exception as e:
            print(f'Exception on get_last_frame : {e}')
            return ""


    def get_last_frame(self, input_filename, output_filename) -> str:
        try:
            # Load your video
            clip = VideoFileClip(input_filename)

            # Use iter_frames to get the last frame
            last_frame = None
            for frame in clip.iter_frames():
                last_frame = frame
            
            if last_frame is not None:
                # Convert the frame (NumPy array) to an image and save it
                image = Image.fromarray(last_frame)
                image.save(output_filename)

                # Close the clip to release resources
                clip.close()

                # save the full absolute path
                saved_path =  os.path.abspath(output_filename)

                # Copy to COMFYUI input directory
                shutil.copy(saved_path, COMFYUI_DIRECTORY_INPUT)

                # Return the new path inside COMFYUI directory
                return os.path.join(COMFYUI_DIRECTORY_INPUT, os.path.basename(output_filename))
            else:
                print("No frames found in video.")
                return ""

        except Exception as e:
            print(f'Exception on get_last_frame : {e}')
            return ""
        
    
    def create_video_at_time(self, start_time, video_filename, output_filename):
        clip = VideoFileClip(video_filename)

        # Validate start time
        if start_time < 0 or start_time >= clip.duration:
            clip.close()
            raise ValueError(
                f"Error: Start time ({start_time}s) is outside the valid range (0s to {clip.duration:.2f}s)."
            )
        
        #clip it and then concat and save file
        subclip = clip.subclipped(start_time)
        final_clip = concatenate_videoclips([subclip])
        final_clip.write_videofile(output_filename, audio_codec='aac')
    
    def concat_videos(self, video_path_list, output_path, fps=30):
        """
        Concatenate multiple videos end-to-end into one video.
        :param video_path_list: list of paths to video files (in order)
        :param output_path: path for the resulting video
        :param fps: frames per second for output
        """
        clips = []
        for path in video_path_list:
            clip = VideoFileClip(path)
            clips.append(clip)
        # Combine them
        final = concatenate_videoclips(clips, method="compose")
        # Write out the final video
        final.write_videofile(output_path, audio_codec='aac', fps=fps)
