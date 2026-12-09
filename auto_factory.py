import os
import sys
import json
import requests
from yt_dlp import YoutubeDL
from moviepy.editor import VideoFileClip, TextClip, CompositeVideoClip, AudioFileClip, afx

def fetch_top_video(api_key, channel_ids):
    print("🤖 Zane Engine: Scanning target channels for peak attention...")
    best_url = "https://youtube.com"
    max_views = 0
    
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
        except:
            continue
    return best_url

def render_zane_spectacle(video_url, config):
    print(f"📥 Harvesting source asset: {video_url}")
    raw_path = "source.mp4"
    ydl_opts = {'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]', 'outtmpl': raw_path, 'noplaylist': True}
    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([video_url])
        
    print("✂️ Executing visual transformations and fingerprinting...")
    clip = VideoFileClip(raw_path).subclip(30, 80)
    flipped = clip.fx(VideoFileClip.horizontal_flip)
    
    w, h = flipped.size
    target_w = int(h * (9/16))
    x1 = (w - target_w) // 2
    cropped = flipped.crop(x1=x1, y1=0, width=target_w, height=h)
    
    print("🎵 Creating Audio Layer...")
    # Creates temporary blank audio if signature music asset isn't uploaded yet
    if os.path.exists(config["engine_settings"]["signature_music"]):
        bg_music = AudioFileClip(config["engine_settings"]["signature_music"]).subclip(0, 50).volumex(0.3)
        mixed_audio = afx.audio_loop(bg_music, duration=50)
        final_clip = cropped.set_audio(mixed_audio)
    else:
        final_clip = cropped
    
    print("🖼️ Splicing high-retention automated frame thumbnail...")
    action_text = TextClip("BOOM!", fontsize=80, color='yellow', font='Arial-Bold', stroke_color='black', stroke_width=4).set_position('center').set_duration(1)
    
    ready_short = CompositeVideoClip([final_clip, action_text.set_start(15)])
    
    output_name = "ZANE_READY_TO_POST.mp4"
    ready_short.write_videofile(output_name, codec="libx264", audio_codec="aac", fps=30)
    print(f"🚀 Master File Formatted and Sealed: {output_name}")

if __name__ == "__main__":
    with open("config.json") as f:
        config = json.load(f)
    api_key = os.getenv("YOUTUBE_API_KEY", "")
    target = fetch_top_video(api_key, config["target_channels"])
    render_zane_spectacle(target, config)
