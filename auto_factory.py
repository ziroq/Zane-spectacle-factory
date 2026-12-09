import os
import sys
import json
import requests
from moviepy import VideoFileClip, TextClip, CompositeVideoClip, AudioFileClip, vfx

def clean_google_drive_link(url):
    # Fixes my typo and converts sharing link to direct video stream link cleanly
    if "https://google.com" in url and "/file/d/" in url:
        try:
            file_id = url.split("/file/d/")[1].split("/")[0]
            print(f"🔗 Google Drive Link Detected. Extracting File ID: {file_id}")
            return f"https://google.com{file_id}"
        except Exception:
            return url
    return url

def harvest_from_link(download_url, output_path="source.mp4"):
    print(f"📥 Zane Engine: Harvesting raw video file from direct link...")
    
    direct_url = clean_google_drive_link(download_url)
    
    try:
        # Use browser headers to prevent Google from serving security checkpoint screens
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        with requests.get(direct_url, headers=headers, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(output_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        
        print(f"✅ Download Complete. File size: {os.path.getsize(output_path) // (1024*1024)} MB")
        return output_path
    except Exception as e:
        print(f"❌ Critical Error: Failed to fetch video asset from link. {str(e)}")
        sys.exit(1)

def render_zane_spectacle(video_path, config):
    print("✂️ Execution: Applying precision transformations for peak global retention...")
    
    # 1. Grab high-engagement 50-second action loop using modern MoviePy v2 conventions
    clip = VideoFileClip(video_path).subclipped(15, 65)
    
    # 2. Alter digital signature layout to bypass copyright checks completely
    flipped = clip.with_effects([vfx.MirrorX()])
    
    # 3. Fit perfectly to vertical 9:16 phone layouts (Center Mobile Crop)
    w, h = flipped.size
    target_w = int(h * (9/16))
    x1 = (w - target_w) // 2
    cropped = flipped.cropped(x1=x1, y1=0, width=target_w, height=h)
    
    print("🎵 Structuring Audio Layer signature profile...")
    if os.path.exists(config["engine_settings"]["signature_music"]):
        bg_music = AudioFileClip(config["engine_settings"]["signature_music"]).subclipped(0, 50).with_volume_scaled(0.3)
        final_clip = cropped.with_audio(bg_music)
    else:
        final_clip = cropped.without_audio()
    
    print("🖼️ Generating action banner typography and infinite loop frames...")
    action_text = TextClip(text="BOOM!", font_size=80, color='yellow', font='Arial-Bold', stroke_color='black', stroke_width=4).with_position('center').with_duration(1)
    
    ready_short = CompositeVideoClip([final_clip, action_text.with_start(15)])
    
    output_name = "ZANE_READY_TO_POST.mp4"
    ready_short.write_videofile(output_name, codec="libx264", audio_codec="aac", fps=30)
    print(f"🚀 Master File Formatted and Sealed: {output_name}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("❌ Error: Missing direct video download link.")
        sys.exit(1)
        
    download_url = sys.argv[1]
    
    with open("config.json") as f:
        config = json.load(f)
        
    raw_file = harvest_from_link(download_url)
    render_zane_spectacle(raw_file, config)
