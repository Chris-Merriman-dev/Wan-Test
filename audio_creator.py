'''
Created By : Christian Merriman
'''
from tiktokvoice import *
from mutagen.mp3 import MP3
import numpy as np

class AudioCreator:

    def __init__(self):
        pass
    
    #loads mp3 to get length in seconds (get the high of it)
    def get_mp3_length(self, filename):
        audio = MP3(filename)        
        seconds = np.ceil(audio.info.length)

        return seconds
    
    #get rid of characters that our text to sound cannot handle
    def clean_text_file(self, text) -> str:
        clean_text = text
        clean_text = clean_text.replace('#','')
        clean_text = clean_text.replace('*','')
        clean_text = clean_text.replace('—','-')
        clean_text = clean_text.replace('’',f"""'""")
        clean_text = clean_text.replace('..','')
        clean_text = clean_text.replace('–','-')
        clean_text = clean_text.replace('…','.')
        clean_text = clean_text.replace('”','"')
        clean_text = clean_text.replace('“','"')

        return clean_text

    def create_audio_mp3(self, text, voice, filename):
        tts(self.clean_text_file(text), voice, filename, False)
        #tts(text, 'en_female_emotional', filename, False)
        