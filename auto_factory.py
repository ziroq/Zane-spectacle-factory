def clean_google_drive_link(url):
    # Converts a Google Drive share link into a direct download link
    if "drive.google.com" in url and "/file/d/" in url:
        try:
            file_id = url.split("/file/d/")[1].split("/")[0].split("?")[0]
            print(f"🔗 Google Drive Link Detected. Auto-converting ID: {file_id}")
            return f"https://drive.google.com/uc?export=download&id={file_id}"
        except Exception as e:
            print(f"URL parsing warning: {str(e)}")
            return url
    return url

def harvest_from_link(download_url, output_path="source.mp4"):
    print("📥 Zane Engine: Harvesting raw video file from direct link...")

    direct_url = clean_google_drive_link(download_url)
    print(f"🔗 Target download node endpoint: {direct_url}")

    try:
        session = requests.Session()
        session.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})

        r = session.get(direct_url, stream=True, timeout=60)
        r.raise_for_status()

        # Large files show a virus-scan warning first; Google sends a confirm token to continue
        token = next((v for k, v in r.cookies.items() if k.startswith("download_warning")), None)
        if token:
            r.close()
            r = session.get(direct_url, params={"confirm": token}, stream=True, timeout=60)
            r.raise_for_status()

        if "text/html" in r.headers.get("Content-Type", ""):
            raise RuntimeError("Google returned a web page instead of the video. Make sure the file is shared as 'Anyone with the link'.")

        with open(output_path, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        file_size = os.path.getsize(output_path)
        print(f"✅ Download Complete. File size: {file_size // (1024*1024)} MB ({file_size} bytes)")
        return output_path
    except Exception as e:
        print(f"❌ Critical Error: Failed to fetch video asset from link. {str(e)}")
        sys.exit(1)
