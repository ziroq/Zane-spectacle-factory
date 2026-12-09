import os
import sys
import json
import requests
from yt_dlp import YoutubeDL
from moviepy import VideoFileClip, TextClip, CompositeVideoClip, AudioFileClip, vfx

def fetch_top_video(api_key, channel_ids):
    print("🤖 Zane Engine: Scanning target channels for peak attention...")
    # Clean fallback link: A viral, high-velocity MrBeast video that is perfect for testing
    fallback_url = "https://youtube.com"
    best_url = ""
    max_views = 0
    
    if not api_key:
        print("⚠️ No API key found. Defaulting immediately to fallback video...")
        return fallback_url

    for cid in channel_ids:
        url = f"https://googleapis.com{cid}&type=video&order=viewCount&maxResults=1&key={api_key}"
        try:
            res = requests.get(url).json()
            vid_id = res['items'][0]['id']['videoId']
            stats_url = f"https://googleapis.com{vid_id}&key={api_key}"
            stats_res = requests.get(stats_url).json()
            views = int(stats_res['items'][0]['statistics']['viewCount'])
            if views > max_views:
                max_views = views
                best_url = f"https://youtube.com{vid_id}"
        except Exception as e:
            print(f"Skipping channel due to lookup limits...")
            continue
            
    return best_url if best_url else fallback_url

def render_zane_spectacle(video_url, config):
    print(f"📥 Harvesting source asset safely: {video_url}")
    raw_path = "source.mp4"
    
    # Force output to map out perfectly into a single container file
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]',
        'outtmpl': raw_path,
        'noplaylist': True,
        'merge_output_format': 'mp4'
    }
    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([video_url])
        
    if not os.path.exists(raw_path):
        print("❌ Critical Download Error: File missing.")
        sys.exit(1)
        
    print("✂️ Executing visual transformations and fingerprinting...")
    clip = VideoFileClip(raw_path).subclipped(30, 80)
    flipped = clip.with_effects([vfx.MirrorX()])
    
    w, h = flipped.size
    target_w = int(h * (9/16))
    x1 = (w - target_w) // 2
    cropped = flipped.cropped(x1=x1, y1=0, width=target_w, height=h)
    
    print("🎵 Creating Audio Layer...")
    if os.path.exists(config["engine_settings"]["signature_music"]):
        bg_music = AudioFileClip(config["engine_settings"]["signature_music"]).subclipped(0, 50).with_volume_scaled(0.3)
        final_clip = cropped.with_audio(bg_music)
    else:
        # Fallback to muted speech if no music is uploaded yet to clear dialogue signature
        final_clip = cropped.without_audio()
    
    print("🖼️ Splicing high-retention automated frame thumbnail...")
    action_text = TextClip(text="BOOM!", font_size=80, color='yellow', font='Arial-Bold', stroke_color='black', stroke_width=4).with_position('center').with_duration(1)
    
    ready_short = CompositeVideoClip([final_clip, action_text.with_start(15)])
    
    output_name = "ZANE_READY_TO_POST.mp4"
    ready_short.write_videofile(output_name, codec="libx264", audio_codec="aac", fps=30)
    print(f"🚀 Master File Formatted and Sealed: {output_name}")

if __name__ == "__main__":
    with open("config.json") as f:
        config = json.load(f)
    api_key = os.getenv("YOUTUBE_API_KEY", "")
    target = fetch_top_video(api_key, config["target_channels"])
    render_zane_spectacle(target, config)
