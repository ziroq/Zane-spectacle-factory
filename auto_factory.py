import os
import sys
import json
import requests
from moviepy import VideoFileClip, TextClip, CompositeVideoClip, AudioFileClip, vfx

def harvest_from_link(download_url, output_path="source.mp4"):
    print(f"📥 Zane Engine: Harvesting raw video file from direct link...")
    try:
        # Stream download directly to cloud runner to support massive file sizes seamlessly
        with requests.get(download_url, stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(output_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        print("✅ Download Complete.")
        return output_path
    except Exception as e:
        print(f"❌ Critical Error: Failed to fetch video asset from provided link. {str(e)}")
        sys.exit(1)

def render_zane_spectacle(video_path, config):
    print("✂️ Execution: Applying precision transformations for peak global retention...")
    
    # 1. Grab high-engagement 50-second action loop using modern MoviePy v2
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
        # Strip dialogue signature completely to keep the asset unique to Zane
        final_clip = cropped.without_audio()
    
    print("🖼️ Generating action banner typography and infinite loop frames...")
    action_text = TextClip(text="BOOM!", font_size=80, color='yellow', font='Arial-Bold', stroke_color='black', stroke_width=4).with_position('center').with_duration(1)
    
    ready_short = CompositeVideoClip([final_clip, action_text.with_start(15)])
    
    output_name = "ZANE_READY_TO_POST.mp4"
    ready_short.write_videofile(output_name, codec="libx264", audio_codec="aac", fps=30)
    print(f"🚀 Master File Sealed and Formatted: {output_name}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("❌ Error: Missing direct video download link.")
        sys.exit(1)
        
    download_url = sys.argv[1]
    
    with open("config.json") as f:
        config = json.load(f)
        
    raw_file = harvest_from_link(download_url)
    render_zane_spectacle(raw_file, config)
