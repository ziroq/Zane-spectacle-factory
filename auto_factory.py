import os
import sys
import json
import requests
from yt_dlp import YoutubeDL
from moviepy import VideoFileClip, TextClip, CompositeVideoClip, AudioFileClip, vfx

def fetch_top_video(api_key, channel_ids):
    print("🤖 Zane Engine: Scanning target channels for peak attention...")
    
    # PERMANENT FIX: Hardcoded with your exact, working video watch URL fallback
    fallback_url = "https://youtu.be/KrLj6nc516A?si=ExEcW6KuOUYj1_ur"
    best_url = ""
    max_views = 0
    
    if not api_key:
        print("⚠️ No API key detected. Booting bulletproof fallback video...")
        return fallback_url

    for cid in channel_ids:
        url = f"https://googleapis.com{cid}&type=video&order=viewCount&maxResults=1&key={api_key}"
        try:
            res = requests.get(url, timeout=10).json()
            vid_id = res['items'][0]['id']['videoId']
            stats_url = f"https://googleapis.com{vid_id}&key={api_key}"
            stats_res = requests.get(stats_url, timeout=10).json()
            views = int(stats_res['items'][0]['statistics']['viewCount'])
            if views > max_views:
                max_views = views
                best_url = f"https://youtube.com{vid_id}"
        except Exception:
            # If any channel lookup fails due to server quotas, move to next smoothly
            continue
            
    return best_url if best_url else fallback_url

def render_zane_spectacle(video_url, config):
    print(f"📥 Harvesting source asset safely: {video_url}")
    raw_path = "source.mp4"
    
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]',
        'outtmpl': raw_path,
        'noplaylist': True,
        'merge_output_format': 'mp4',
        'quiet': False
    }
    
    try:
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([video_url])
    except Exception as e:
        print(f"❌ Primary stream extraction dropped. Triggering emergency fallback asset...")
        # Emergency secondary rescue sequence using your hardcoded URL
        emergency_url = "https://youtube.com"
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([emergency_url])
        
    if not os.path.exists(raw_path):
        print("❌ Critical Error: All download stream options exhausted.")
        sys.exit(1)
        
    print("✂️ Executing visual transformations and fingerprinting...")
    # Slices exactly from second 10 to 60 using modern MoviePy v2 conventions
    clip = VideoFileClip(raw_path).subclipped(10, 60)
    flipped = clip.with_effects([vfx.MirrorX()])
    
    w, h = flipped.size
    target_w = int(h * (9/16))
    x1 = (w - target_w) // 2
    cropped = flipped.cropped(x1=x1, y1=0, width=target_w, height=h)
    
    print("🎵 Structuring Audio Layer signature profile...")
    if os.path.exists(config["engine_settings"]["signature_music"]):
        bg_music = AudioFileClip(config["engine_settings"]["signature_music"]).subclipped(0, 50).with_volume_scaled(0.3)
        final_clip = cropped.with_audio(bg_music)
    else:
        # Erase vocals completely to make the visual asset unique if no music track exists
        final_clip = cropped.without_audio()
    
    print("🖼️ Generating action banner typography...")
    action_text = TextClip(text="BOOM!", font_size=80, color='yellow', font='Arial-Bold', stroke_color='black', stroke_width=4).with_position('center').with_duration(1)
    
    ready_short = CompositeVideoClip([final_clip, action_text.with_start(15)])
    
    output_name = "ZANE_READY_TO_POST.mp4"
    ready_short.write_videofile(output_name, codec="libx264", audio_codec="aac", fps=30)
    print(f"🚀 Master File Sealed and Formatted: {output_name}")

if __name__ == "__main__":
    with open("config.json") as f:
        config = json.load(f)
    api_key = os.getenv("YOUTUBE_API_KEY", "")
    target = fetch_top_video(api_key, config["target_channels"])
    render_zane_spectacle(target, config)
    
