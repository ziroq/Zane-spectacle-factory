#!/usr/bin/env python3
# ================================================================
# AUTO FACTORY
# Google Drive Download Engine + MoviePy v2 Rendering Pipeline
# Headless GitHub Actions / Ubuntu Compatible
# ================================================================

import os
import re
import sys
import json
import time
import logging
from pathlib import Path
from typing import Optional

import requests

from moviepy import (
    VideoFileClip,
    TextClip,
    CompositeVideoClip,
    AudioFileClip,
    vfx,
)


# ================================================================
# LOGGING
# ================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | AUTO_FACTORY | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger("AUTO_FACTORY")


# ================================================================
# GLOBAL CONFIGURATION
# ================================================================

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_FILE = SCRIPT_DIR / "config.json"
SOURCE_FILE = Path.cwd() / "source.mp4"
OUTPUT_FILE = Path.cwd() / "ZANE_READY_TO_POST.mp4"

CHUNK_SIZE = 8 * 1024 * 1024
MINIMUM_FILE_SIZE = 1024 * 1024
DOWNLOAD_TIMEOUT = (30, 300)
MAX_DOWNLOAD_RETRIES = 3
DRIVE_DOWNLOAD_URL = "https://drive.google.com/uc"
DRIVE_USERCONTENT_URL = "https://drive.usercontent.google.com/download"


# ================================================================
# CONFIGURATION LOADER
# ================================================================

DEFAULT_CONFIG = {
    "download": {
        "chunk_size": CHUNK_SIZE,
        "timeout_connect": 30,
        "timeout_read": 300,
        "max_retries": 3,
        "minimum_file_size_mb": 1,
        "user_agent": (
            "Mozilla/5.0 (X11; Linux x86_64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
    },
    "video": {
        "input_file": "source.mp4",
        "output_file": "ZANE_READY_TO_POST.mp4",
        "start_time": 15,
        "end_time": 65,
        "fps": 30,
        "codec": "libx264",
        "audio_codec": "aac",
        "target_width": 1080,
        "target_height": 1920,
        "text": "BOOM!",
        "text_font_size": 80,
        "text_color": "yellow",
        "text_font": "Arial-Bold",
        "text_stroke_color": "black",
        "text_stroke_width": 4,
        "text_duration": 1,
        "text_start": 15,
    },
}


def load_config():
    if not CONFIG_FILE.exists():
        logger.warning("config.json not found. Using built-in defaults.")
        return DEFAULT_CONFIG.copy()

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            user_config = json.load(file)

        if not isinstance(user_config, dict):
            raise ValueError("Configuration root must be a JSON object.")

        config = json.loads(json.dumps(DEFAULT_CONFIG))

        for section, values in user_config.items():
            if section in config and isinstance(values, dict):
                config[section].update(values)

        logger.info("Configuration loaded successfully.")
        return config

    except Exception as exc:
        raise RuntimeError(f"Failed to load config.json: {exc}") from exc


# ================================================================
# GOOGLE DRIVE FILE ID EXTRACTION
# ================================================================

def extract_drive_file_id(url: str) -> str:
    if not url or not isinstance(url, str):
        raise ValueError("A valid Google Drive URL is required.")

    patterns = [
        r"/file/d/([a-zA-Z0-9_-]+)",
        r"/document/d/([a-zA-Z0-9_-]+)",
        r"/spreadsheets/d/([a-zA-Z0-9_-]+)",
        r"/presentation/d/([a-zA-Z0-9_-]+)",
        r"[?&]id=([a-zA-Z0-9_-]+)",
        r"/uc\?.*?id=([a-zA-Z0-9_-]+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    raise ValueError("Unable to extract Google Drive File ID from supplied URL.")


# ================================================================
# GOOGLE DRIVE CONFIRMATION TOKEN EXTRACTION
# ================================================================

def extract_confirmation_token(response, html: str = "") -> Optional[str]:
    for cookie_name, cookie_value in response.cookies.items():
        if cookie_name.startswith("download_warning"):
            logger.info("Google Drive confirmation cookie detected.")
            return cookie_value

    patterns = [
        r'name=["\']confirm["\']\s+value=["\']([^"\']+)["\']',
        r'value=["\']([^"\']+)["\']\s+name=["\']confirm["\']',
        r'[?&]confirm=([a-zA-Z0-9_-]+)',
        r'download_warning[^"\']*["\']',
    ]

    for index, pattern in enumerate(patterns):
        match = re.search(pattern, html, flags=re.IGNORECASE)
        if match:
            token = match.group(1)
            if index == 3:
                continue
            logger.info("Google Drive confirmation token extracted from HTML.")
            return token

    for cookie in getattr(getattr(response.request, "_cookies", None), "jar", []):
        if cookie.name.startswith("download_warning"):
            return cookie.value

    return None


# ================================================================
# GOOGLE DRIVE DOWNLOAD ENGINE
# ================================================================

def download_google_drive_file(drive_url: str, destination: Path, config: dict):
    file_id = extract_drive_file_id(drive_url)
    download_config = config["download"]

    chunk_size = int(download_config.get("chunk_size", CHUNK_SIZE))
    timeout = (
        int(download_config.get("timeout_connect", 30)),
        int(download_config.get("timeout_read", 300)),
    )
    retries = int(download_config.get("max_retries", MAX_DOWNLOAD_RETRIES))
    minimum_size = int(float(download_config.get("minimum_file_size_mb", 1)) * 1024 * 1024)

    logger.info("Google Drive File ID: %s", file_id)
    session = requests.Session()
    session.headers.update({
        "User-Agent": download_config.get(
            "user_agent", DEFAULT_CONFIG["download"]["user_agent"]
        ),
        "Accept": "*/*",
    })

    temporary_file = destination.with_suffix(destination.suffix + ".part")

    try:
        for attempt in range(1, retries + 1):
            logger.info("Download attempt %s/%s", attempt, retries)
            response = None

            try:
                params = {"export": "download", "id": file_id}
                response = session.get(
                    DRIVE_DOWNLOAD_URL,
                    params=params,
                    stream=True,
                    timeout=timeout,
                    allow_redirects=True,
                )
                response.raise_for_status()
                content_type = response.headers.get("Content-Type", "").lower()

                if "text/html" in content_type:
                    html = response.text
                    token = extract_confirmation_token(response, html)
                    if not token:
                        raise RuntimeError(
                            "Google Drive returned an HTML page without a recognized "
                            "confirmation token. Check sharing permissions and access."
                        )

                    response.close()
                    logger.info("Large-file confirmation detected. Retrying with token.")
                    response = session.get(
                        DRIVE_DOWNLOAD_URL,
                        params={"export": "download", "id": file_id, "confirm": token},
                        stream=True,
                        timeout=timeout,
                        allow_redirects=True,
                    )
                    response.raise_for_status()
                    content_type = response.headers.get("Content-Type", "").lower()

                    if "text/html" in content_type:
                        response.close()
                        logger.info("Trying Google's secondary download endpoint.")
                        response = session.get(
                            DRIVE_USERCONTENT_URL,
                            params={"id": file_id, "export": "download", "confirm": token},
                            stream=True,
                            timeout=timeout,
                            allow_redirects=True,
                        )
                        response.raise_for_status()
                        content_type = response.headers.get("Content-Type", "").lower()

                if "text/html" in content_type:
                    raise RuntimeError(
                        "Google Drive returned HTML instead of video data. "
                        "Download was not accepted."
                    )

                logger.info("Download response accepted. Starting streaming.")
                downloaded_bytes = 0
                first_chunk = True

                with open(temporary_file, "wb") as output:
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if not chunk:
                            continue
                        if first_chunk:
                            first_chunk = False
                            if chunk.lstrip().lower().startswith((b"<!doctype html", b"<html")):
                                raise RuntimeError(
                                    "Received an HTML warning page instead of the requested video."
                                )
                        output.write(chunk)
                        downloaded_bytes += len(chunk)

                response.close()

                if downloaded_bytes < minimum_size:
                    raise RuntimeError(
                        "Downloaded file is smaller than the minimum permitted size "
                        f"of 1 MB. Received: {downloaded_bytes / 1048576:.2f} MB"
                    )

                if not temporary_file.exists():
                    raise RuntimeError("Temporary download file was not created.")

                os.replace(temporary_file, destination)
                file_size_mb = destination.stat().st_size / 1048576
                logger.info("DOWNLOAD COMPLETE: %.2f MB", file_size_mb)
                logger.info("Saved video: %s", destination)
                return destination

            except Exception as exc:
                logger.error("Download attempt %s failed: %s", attempt, exc)
                if response is not None:
                    response.close()
                if temporary_file.exists():
                    temporary_file.unlink()
                if attempt >= retries:
                    raise RuntimeError(
                        f"Google Drive download failed after {retries} attempts: {exc}"
                    ) from exc
                time.sleep(min(5 * attempt, 15))

    finally:
        session.close()
        if temporary_file.exists():
            temporary_file.unlink()


# ================================================================
# VIDEO FONT RESOLUTION
# ================================================================

def resolve_font(requested_font: str) -> str:
    import subprocess
    import os

    fallback_fonts = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]

    # Check whether the requested font is an actual file.
    if requested_font and os.path.isfile(requested_font):
        return requested_font

    # Ask Ubuntu fontconfig to locate the requested font.
    try:
        result = subprocess.run(
            [
                "fc-match",
                "-f",
                "%{file}",
                requested_font
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=True
        )

        resolved_font = result.stdout.strip()

        if resolved_font and os.path.isfile(resolved_font):
            return resolved_font

    except (subprocess.SubprocessError, OSError):
        pass

    # Guaranteed fallback candidates.
    for font_path in fallback_fonts:
        if os.path.isfile(font_path):
            return font_path

    raise RuntimeError(
        "FATAL: No usable TrueType font found. "
        "Install fonts-dejavu-core on Ubuntu."
    )

# ================================================================
# CENTER-CROP TO VERTICAL 9:16
# ================================================================

def crop_to_vertical(video, target_width, target_height):
    source_width, source_height = video.size

    if source_width <= 0 or source_height <= 0:
        raise ValueError("Invalid source video dimensions.")

    target_ratio = target_width / target_height
    source_ratio = source_width / source_height

    if source_ratio > target_ratio:
        crop_height = source_height
        crop_width = int(source_height * target_ratio)
    else:
        crop_width = source_width
        crop_height = int(source_width / target_ratio)

    x_center = source_width / 2
    y_center = source_height / 2

    logger.info(
        "Center cropping: %sx%s -> %sx%s",
        source_width, source_height, crop_width, crop_height
    )

    return video.cropped(
        x_center=x_center,
        y_center=y_center,
        width=crop_width,
        height=crop_height,
    ).resized(new_size=(target_width, target_height))


# ================================================================
# MOVIEPY V2 VIDEO RENDERING PIPELINE
# ================================================================

def render_video(input_file: Path, output_file: Path, config: dict):
    video_config = config["video"]
    start_time = float(video_config.get("start_time", 15))
    end_time = float(video_config.get("end_time", 65))
    fps = int(video_config.get("fps", 30))
    target_width = int(video_config.get("target_width", 1080))
    target_height = int(video_config.get("target_height", 1920))

    if end_time <= start_time:
        raise ValueError("Video end_time must be greater than start_time.")
    if fps <= 0:
        raise ValueError("FPS must be greater than zero.")
    if target_width <= 0 or target_height <= 0:
        raise ValueError("Invalid output resolution.")
    if not input_file.exists():
        raise FileNotFoundError(f"Source video not found: {input_file}")

    logger.info("Opening source video: %s", input_file)
    source_clip = None
    trimmed_clip = None
    mirrored_clip = None
    cropped_clip = None
    silent_clip = None
    text_clip = None
    final_clip = None

    try:
        source_clip = VideoFileClip(str(input_file))
        logger.info("Source duration: %.2f seconds", source_clip.duration)
        logger.info("Source resolution: %sx%s", source_clip.w, source_clip.h)

        if source_clip.duration < end_time:
            raise ValueError(
                f"Source video duration is {source_clip.duration:.2f}s. "
                f"At least {end_time:.2f}s is required."
            )

        trimmed_clip = source_clip.subclipped(start_time, end_time)
        logger.info("Extracted segment: %.2f seconds", trimmed_clip.duration)

        mirrored_clip = trimmed_clip.with_effects([vfx.MirrorX()])
        logger.info("Horizontal mirror effect applied.")

        cropped_clip = crop_to_vertical(mirrored_clip, target_width, target_height)
        logger.info("Vertical 9:16 conversion complete.")

        silent_clip = cropped_clip.without_audio()
        logger.info("Original audio track removed.")

        text_content = video_config.get("text", "BOOM!")
        requested_font = video_config.get("text_font", "Arial-Bold")
        font = resolve_font(requested_font)

        text_clip = TextClip(
            text=text_content,
            font_size=int(video_config.get("text_font_size", 80)),
            color=video_config.get("text_color", "yellow"),
            font=font,
            stroke_color=video_config.get("text_stroke_color", "black"),
            stroke_width=int(video_config.get("text_stroke_width", 4)),
        ).with_position("center").with_duration(
            float(video_config.get("text_duration", 1))
        ).with_start(float(video_config.get("text_start", 15)))

        logger.info("Text overlay created: %s", text_content)

        final_clip = CompositeVideoClip(
            [silent_clip, text_clip],
            size=(target_width, target_height),
        ).with_duration(silent_clip.duration)

        output_file.parent.mkdir(parents=True, exist_ok=True)
        logger.info("Starting final video rendering.")

        final_clip.write_videofile(
            str(output_file),
            codec=video_config.get("codec", "libx264"),
            audio_codec=video_config.get("audio_codec", "aac"),
            audio=False,
            fps=fps,
            preset="medium",
            threads=2,
            logger="bar",
            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
        )

        if not output_file.exists():
            raise RuntimeError("Rendering finished without producing an output file.")

        output_size = output_file.stat().st_size
        if output_size == 0:
            raise RuntimeError("Final output file is empty.")

        logger.info("=" * 60)
        logger.info("VIDEO RENDERING SUCCESSFUL")
        logger.info("Output: %s", output_file)
        logger.info("Output size: %.2f MB", output_size / 1048576)
        logger.info("Output resolution: %sx%s", target_width, target_height)
        logger.info("Output FPS: %s", fps)
        logger.info("Output duration: %.2f seconds", final_clip.duration)
        logger.info("=" * 60)
        return output_file

    finally:
        clips = [
            final_clip,
            text_clip,
            silent_clip,
            cropped_clip,
            mirrored_clip,
            trimmed_clip,
            source_clip,
        ]
        closed = set()
        for clip in clips:
            if clip is None or id(clip) in closed:
                continue
            closed.add(id(clip))
            try:
                clip.close()
            except Exception as exc:
                logger.warning("Resource cleanup warning: %s", exc)


# ================================================================
# MAIN EXECUTION
# ================================================================

def main():
    logger.info("=" * 60)
    logger.info("AUTO FACTORY INITIALIZING")
    logger.info("=" * 60)

    if len(sys.argv) < 2:
        raise SystemExit(
            "USAGE: python auto_factory.py "
            "'https://drive.google.com/file/d/FILE_ID/view'"
        )

    drive_url = sys.argv[1]
    config = load_config()

    input_file = Path(config["video"].get("input_file", "source.mp4"))
    output_file = Path(config["video"].get("output_file", "ZANE_READY_TO_POST.mp4"))

    if not input_file.is_absolute():
        input_file = Path.cwd() / input_file
    if not output_file.is_absolute():
        output_file = Path.cwd() / output_file

    logger.info("PHASE 1: GOOGLE DRIVE DOWNLOAD")
    downloaded_file = download_google_drive_file(drive_url, input_file, config)

    logger.info("PHASE 2: VIDEO PROCESSING")
    final_output = render_video(downloaded_file, output_file, config)

    logger.info("=" * 60)
    logger.info("AUTO FACTORY EXECUTION COMPLETE")
    logger.info("SOURCE: %s", downloaded_file)
    logger.info("FINAL VIDEO: %s", final_output)
    logger.info("=" * 60)


# ================================================================
# ENTRY POINT
# ================================================================

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.error("Execution interrupted by user.")
        sys.exit(130)
    except Exception as error:
        logger.exception("AUTO FACTORY FAILED: %s", error)
        sys.exit(1)
