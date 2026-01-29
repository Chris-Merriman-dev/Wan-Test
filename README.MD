# Wan 2.2 Long-Form Video Automator

**Created:** October 2024  
**Project Status:** Learning / Experimental (Optimized for 16GB VRAM)

---

## 🎥 Purpose
This project was built to automate the generation of extended-length videos using **Wan 2.2**. The workflow leverages a **Local LLM** to brainstorm video topics, generates a high-detail **Flux.1** image as a base, and then procedurally pieces together video segments to create a longer cinematic result.

## 🛠️ Key Features
* **LLM Topic Selection:** Automatically selects a theme and directs the creative flow.
* **Flux-to-Wan Pipeline:** Uses a high-detail Flux.1 image as the foundational frame for Wan 2.2 video generation.
* **Voice Integration (Experimental):** Includes a module for character speech.
    * **Note on Voice:** Due to 16GB VRAM limits, high quality is slow and low quality is currently inconsistent. 
    * **Trimming Logic:** The script is set to automatically remove the starting sections of voice videos to ensure smoother stitching. Set to `True` in the script to test this feature.
* **Global Scaling:** Easily adjustable `HEIGHT` and `WIDTH` variables to control video dimensions.

## ⚠️ Important Configuration Notes
* **Color Match:** Currently has "Color Match" enabled for video creation. While it helps with consistency, it may occasionally degrade color quality. This will be removed in future iterations.
* **Pathing:** You **must** update the `COMFYUI_DIRECTORY` variable to point to your specific installation path.
* **Mandatory Weights:** You must download **RealESRGAN** weights and place them in your weights directory. Check the `weights` variable in the code for specific filenames.

---

## 🚀 How to Use
1.  **Set Dimensions:** Configure your global `HEIGHT` and `WIDTH`.
2.  **Set Paths:** Update the ComfyUI installation paths in the script.
3.  **Prompting:** The system is optimized for high-detail prompts (e.g., *Character with a P90 fighting monsters*) without needing to re-describe images loaded via Flux Kontext.
4.  **Run:** The LLM will pick a topic and begin the Flux-to-Wan generation sequence.

---

## 📝 Disclaimer
This project was created for fun and learning. It is optimized for mid-range hardware (16GB VRAM). Feel free to tweak the stitching logic or the voice-removal timestamps to fit your specific needs.