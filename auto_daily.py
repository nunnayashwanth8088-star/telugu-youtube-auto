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

CATEGORIES = [
    "Everyday Tech & Smartphone Safety Tips",
    "Personal Finance & Money Saving Rules",
    "AI Tools & Productivity Tricks",
    "Science & Space Amazing Facts",
    "Cyber Scam & Online Fraud Awareness",
    "Health & Daily Brain Habits"
]

def generate_daily_plan():
    category = random.choice(CATEGORIES)
    history = ""
    if os.path.exists("used_topics.txt"):
        with open("used_topics.txt", "r", encoding="utf-8") as f:
            history = f.read()[-1500:]

    prompt = f"""
    Pick ONE fresh, engaging everyday topic in the category: "{category}".
    Avoid repeating any of these past topics:
    {history}

    Return ONLY valid JSON (no markdown fences) with these exact keys:
    {{
      "topic_english": "Short topic name in English",
      "youtube_title": "Catchy Telugu title under 70 chars ending with #Shorts",
      "youtube_description": "2-line Telugu summary with 3 hashtags including #Shorts",
      "voiceover_telugu": "40-to-45 second conversational Telugu explainer script (around 75-90 Telugu words, no emojis, no special symbols)",
      "scenes": [
        {{"image_prompt": "2D flat vector explainer illustration, vibrant modern colors, clean icons, minimal background, no text, showing opening hook", "telugu_banner": "Short 2-4 word Telugu hook"}},
        {{"image_prompt": "2D flat vector explainer illustration, vibrant modern colors, clean icons, minimal background, no text, showing first key point", "telugu_banner": "Short 2-4 word Telugu point 1"}},
        {{"image_prompt": "2D flat vector explainer illustration, vibrant modern colors, clean icons, minimal background, no text, showing second key point", "telugu_banner": "Short 2-4 word Telugu point 2"}},
        {{"image_prompt": "2D flat vector explainer illustration, vibrant modern colors, clean icons, minimal background, no text, showing final takeaway", "telugu_banner": "Short 2-4 word Telugu takeaway"}}
      ]
    }}
    """
    text_api = "https://" + "text.pollinations.ai/"
    resp = requests.post(
        text_api,
        json={
            "messages": [{"role": "user", "content": prompt}],
            "model": "openai",
            "jsonMode": True
        },
        timeout=60
    )
    resp.raise_for_status()
    raw = resp.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    data = json.loads(raw)

    with open("used_topics.txt", "a", encoding="utf-8") as f:
        f.write(data["topic_english"] + "\n")
    with open("script.txt", "w", encoding="utf-8") as f:
        f.write(data["voiceover_telugu"])
    return data

def add_top_telugu_banner(img, banner_text):
    img = img.resize((1080, 1920), Image.Resampling.LANCZOS).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.truetype("NotoSansTelugu-Bold.ttf", 54)

    draw.rounded_rectangle([80, 110, 1000, 250], radius=32, fill=(15, 23, 42, 215), outline=(56, 189, 248, 255), width=4)
    text_w = draw.textlength(banner_text, font=font)
    x = max(110, (1080 - text_w) / 2)
    draw.text((x, 145), banner_text, font=font, fill=(255, 255, 255, 255))

    return Image.alpha_composite(img, overlay).convert("RGB")

def create_fallback_card(idx, banner_text):
    colors = [("#1E3A8A", "#38BDF8"), ("#0F766E", "#34D399"), ("#4338CA", "#A78BFA"), ("#1E293B", "#FBBF24")]
    bg, accent = colors[(idx - 1) % 4]
    img = Image.new("RGB", (1080, 1920), bg)
    draw = ImageDraw.Draw(img)
    draw.ellipse([140, 360, 940, 1160], fill=accent)
    draw.rounded_rectangle([90, 620, 990, 1180], radius=45, fill="#0F172A", outline=accent, width=6)
    font = ImageFont.truetype("NotoSansTelugu-Bold.ttf", 64)
    draw.text((140, 820), banner_text, font=font, fill="#FFFFFF")
    img.save(f"scene{idx}.png")

def build_ai_scenes(scenes):
    img_base = "https://" + "image.pollinations.ai/prompt/"
    for idx, sc in enumerate(scenes, start=1):
        out_file = f"scene{idx}.png"
        if os.path.exists(out_file):
            os.remove(out_file)

        if idx > 1:
            time.sleep(6)  # Pause between requests to avoid rate limits

        encoded_prompt = urllib.parse.quote(sc["image_prompt"][:180])
        seed = random.randint(1, 999999)
        url = f"{img_base}{encoded_prompt}?width=768&height=1344&model=flux&nologo=true&seed={seed}"

        print(f"Generating Scene {idx} AI illustration...")
        saved = False
        for attempt in range(2):
            try:
                img_resp = requests.get(url, timeout=90)
                if img_resp.status_code == 200 and len(img_resp.content) > 5000:
                    img = Image.open(io.BytesIO(img_resp.content))
                    final_img = add_top_telugu_banner(img, sc["telugu_banner"])
                    final_img.save(out_file)
                    print(f"Saved AI illustration: {out_file}")
                    saved = True
                    break
                else:
                    print(f"Scene {idx} attempt {attempt+1} status {img_resp.status_code}, waiting 8s...")
                    time.sleep(8)
            except Exception as e:
                print(f"Scene {idx} attempt {attempt+1} error: {e}")
                time.sleep(8)

        if not saved:
            print(f"Scene {idx} rate-limited, using clean fallback card.")
            create_fallback_card(idx, sc["telugu_banner"])

if __name__ == "__main__":
    plan = generate_daily_plan()
    print("Today's Topic:", plan["topic_english"])
    build_ai_scenes(plan["scenes"])

    subprocess.run([
        "edge-tts", "--voice", "te-IN-MohanNeural",
        "--file", "script.txt",
        "--write-media", "voiceover.mp3",
        "--write-subtitles", "captions.srt"
    ], check=True)

    subprocess.run([
        "ffmpeg", "-y",
        "-i", "scene1.png",
        "-i", "scene2.png",
        "-i", "scene3.png",
        "-i", "scene4.png",
        "-i", "voiceover.mp3",
        "-filter_complex",
        "[0:v]scale=3240:-1,zoompan=z='min(zoom+0.0004,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=360:s=1080x1920:fps=30,setsar=1[v0];"
        "[1:v]scale=3240:-1,zoompan=z='min(zoom+0.0004,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=360:s=1080x1920:fps=30,setsar=1[v1];"
        "[2:v]scale=3240:-1,zoompan=z='min(zoom+0.0004,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=360:s=1080x1920:fps=30,setsar=1[v2];"
        "[3:v]scale=3240:-1,zoompan=z='min(zoom+0.0004,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=360:s=1080x1920:fps=30,setsar=1[v3];"
        "[v0][v1][v2][v3]concat=n=4:v=1:a=0,"
        "subtitles=captions.srt:fontsdir=.:force_style='FontName=Noto Sans Telugu,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=120'[outv]",
        "-map", "[outv]", "-map", "4:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
        "final_short.mp4"
    ], check=True)

    upload_short("final_short.mp4", plan["youtube_title"], plan["youtube_description"])