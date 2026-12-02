import os
import io
import json
import time
import random
import urllib.parse
import subprocess
import requests
from PIL import Image, ImageDraw, ImageFont
from upload_youtube import upload_short

LONG_COMEDY_TOPICS = [
    "Engineering & Diploma Hostel Life vs Relatives Expectations Full Comedy Story",
    "When a Middle-Class Boy Starts Using AI for Everything in Daily Life",
    "The Ultimate Goa & Nandi Hills Trip Plan That Never Leaves the WhatsApp Group",
    "First Day at Office vs College Backbencher Habits Hilarious Comparison",
    "Sunday Morning at a Telugu Household: Mom, Dad, Neighbours & Chai Chaos",
    "When Friends Try to Start a Startup With Zero Budget and 100 Excuses"
]

def generate_10min_story():
    topic = random.choice(LONG_COMEDY_TOPICS)
    history = ""
    if os.path.exists("used_long_topics.txt"):
        with open("used_long_topics.txt", "r", encoding="utf-8") as f:
            history = f.read()[-1500:]

    text_api = "https://" + "text.pollinations.ai/"

    # Step A: Generate 10-chapter outline & YouTube metadata
    outline_prompt = f"""
    Create a hilarious 10-chapter Telugu comedy story outline based on: "{topic}".
    Avoid repeating past titles: {history}

    Return ONLY valid JSON (no markdown fences):
    {{
      "story_title_en": "Short English title",
      "youtube_title": "Funny catchy Telugu comedy story title under 80 chars (DO NOT include #Shorts)",
      "youtube_description": "3-line funny Telugu story summary with hashtags #TeluguComedy #TeluguStories #AIComedy",
      "chapters": [
        {{"chapter_num": 1, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 1 (setup)", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, Indian youth comedy scene, vibrant colors, expressive characters, no text"}},
        {{"chapter_num": 2, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 2", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, expressive comedy reaction, vibrant colors, no text"}},
        {{"chapter_num": 3, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 3", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, chaotic comedy moment, vibrant colors, no text"}},
        {{"chapter_num": 4, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 4", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, friends arguing humorously, vibrant colors, no text"}},
        {{"chapter_num": 5, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 5 (midpoint twist)", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, dramatic shock comedy face, vibrant colors, no text"}},
        {{"chapter_num": 6, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 6", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, overconfident plan failing, vibrant colors, no text"}},
        {{"chapter_num": 7, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 7", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, funny family reaction, vibrant colors, no text"}},
        {{"chapter_num": 8, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 8", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, peak comedy confusion, vibrant colors, no text"}},
        {{"chapter_num": 9, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 9 (climax)", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, hilarious climax scene, vibrant colors, no text"}},
        {{"chapter_num": 10, "telugu_heading": "Short 3-4 word Telugu chapter title", "beat_en": "What happens in chapter 10 (funny ending)", "image_prompt": "Widescreen 16:9 funny 2D cartoon illustration, comedic facepalm ending, vibrant colors, no text"}}
      ]
    }}
    """
    resp = requests.post(
        text_api,
        json={"messages": [{"role": "user", "content": outline_prompt}], "model": "openai", "jsonMode": True},
        timeout=90
    )
    resp.raise_for_status()
    raw = resp.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    plan = json.loads(raw)

    # Step B: Expand each chapter into ~140 Telugu words (10 x 140 = ~1400 words = ~10 minutes)
    full_script_parts = []
    for ch in plan["chapters"]:
        print(f"Writing Telugu script for Chapter {ch['chapter_num']}/10...")
        ch_prompt = f"""
        Write Chapter {ch['chapter_num']} of a hilarious conversational Telugu comedy story titled "{plan['story_title_en']}".
        Chapter focus: {ch['beat_en']}
        Write 135 to 155 Telugu words of funny, engaging storytelling with relatable Telugu dialogues and punchlines.
        Return ONLY plain Telugu text (no English, no emojis, no bullet points, no special symbols).
        """
        ch_resp = requests.post(
            text_api,
            json={"messages": [{"role": "user", "content": ch_prompt}], "model": "openai"},
            timeout=90
        )
        ch_resp.raise_for_status()
        full_script_parts.append(ch_resp.text.strip())
        time.sleep(3)

    with open("used_long_topics.txt", "a", encoding="utf-8") as f:
        f.write(plan["story_title_en"] + "\n")
    with open("long_script.txt", "w", encoding="utf-8") as f:
        f.write("\n\n".join(full_script_parts))

    return plan

def add_widescreen_chapter_bar(img, ch_num, heading):
    img = img.resize((1920, 1080), Image.Resampling.LANCZOS).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.truetype("NotoSansTelugu-Bold.ttf", 40)

    draw.rounded_rectangle([50, 40, 780, 120], radius=22, fill=(15, 23, 42, 220), outline=(250, 204, 21, 255), width=4)
    draw.text((80, 56), f"PART {ch_num}: {heading}", font=font, fill=(255, 255, 255, 255))

    return Image.alpha_composite(img, overlay).convert("RGB")

def create_widescreen_fallback(idx, heading):
    img = Image.new("RGB", (1920, 1080), "#1E293B")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([120, 180, 1800, 900], radius=45, fill="#0F172A", outline="#FACC15", width=8)
    font = ImageFont.truetype("NotoSansTelugu-Bold.ttf", 68)
    draw.text((220, 480), f"PART {idx}: {heading}", font=font, fill="#FFFFFF")
    img.save(f"long_scene{idx}.png")

def build_10_widescreen_scenes(chapters):
    img_base = "https://" + "image.pollinations.ai/prompt/"
    for ch in chapters:
        idx = ch["chapter_num"]
        out_file = f"long_scene{idx}.png"
        if os.path.exists(out_file):
            os.remove(out_file)

        if idx > 1:
            time.sleep(16)

        encoded_prompt = urllib.parse.quote(ch["image_prompt"][:180])
        seed = random.randint(1, 999999)
        url = f"{img_base}{encoded_prompt}?width=1280&height=720&model=flux&nologo=true&seed={seed}"

        print(f"Generating Widescreen Scene {idx}/10...")
        saved = False
        for attempt in range(2):
            try:
                img_resp = requests.get(url, timeout=90)
                if img_resp.status_code == 200 and len(img_resp.content) > 5000:
                    img = Image.open(io.BytesIO(img_resp.content))
                    final_img = add_widescreen_chapter_bar(img, idx, ch["telugu_heading"])
                    final_img.save(out_file)
                    print(f"Saved: {out_file}")
                    saved = True
                    break
                else:
                    time.sleep(16)
            except Exception:
                time.sleep(16)

        if not saved:
            create_widescreen_fallback(idx, ch["telugu_heading"])

if __name__ == "__main__":
    plan = generate_10min_story()
    print("10-Min Comedy Story:", plan["story_title_en"])
    build_10_widescreen_scenes(plan["chapters"])

    print("Synthesizing 10-minute Telugu voiceover & subtitles...")
    subprocess.run([
        "edge-tts", "--voice", "te-IN-MohanNeural",
        "--rate=+5%",
        "--file", "long_script.txt",
        "--write-media", "long_voiceover.mp3",
        "--write-subtitles", "long_captions.srt"
    ], check=True)

    # Render 10-minute 1920x1080 video (62 seconds per chapter x 10 = 620s, trimmed cleanly to audio length)
    print("Rendering 10-minute 1080p MP4 (this takes ~2-3 minutes)...")
    inputs = []
    filters = []
    concat_labels = ""
    for i in range(1, 11):
        inputs.extend(["-loop", "1", "-t", "65", "-i", f"long_scene{i}.png"])
        filters.append(f"[{i-1}:v]scale=1920:1080,setsar=1[v{i-1}];")
        concat_labels += f"[v{i-1}]"

    inputs.extend(["-i", "long_voiceover.mp3"])
    filter_complex = (
        "".join(filters)
        + f"{concat_labels}concat=n=10:v=1:a=0,"
        + "subtitles=long_captions.srt:fontsdir=.:force_style='FontName=Noto Sans Telugu,FontSize=22,PrimaryColour=&H0000FFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=55'[outv]"
    )

    subprocess.run([
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", "[outv]", "-map", "10:a",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
        "long_final.mp4"
    ], check=True)

    upload_short("long_final.mp4", plan["youtube_title"], plan["youtube_description"])