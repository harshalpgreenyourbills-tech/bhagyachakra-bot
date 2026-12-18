import os
import subprocess
import urllib.parse
from pathlib import Path

import imageio_ffmpeg
import requests

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
BG_DIR = Path("assets/backgrounds")
PHOTO_CACHE_DIR = Path("assets/related_photos")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json,*/*",
}
QUERIES = [
    "galaxy stars space nebula",
    "golden cosmic dust particles",
    "purple universe cosmos",
    "spiritual light rays stars",
    "sacred temple diya lamp",
]


def fetch_pixabay_photo(query: str, out_path: Path) -> Path | None:
    """Fetches a single high-quality landscape/spiritual photo from Pixabay API for festivals/topics."""
    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not api_key or not query.strip():
        return None
    if out_path.exists() and out_path.stat().st_size > 10_000:
        return out_path
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        url = (
            f"https://pixabay.com/api/?key={api_key}"
            f"&q={urllib.parse.quote(query.strip())}"
            f"&image_type=photo&safesearch=true&per_page=5&orientation=horizontal"
        )
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
        for hit in hits:
            img_url = hit.get("largeImageURL") or hit.get("webformatURL")
            if not img_url:
                continue
            r_img = requests.get(img_url, headers=HEADERS, timeout=30)
            r_img.raise_for_status()
            if len(r_img.content) > 8_000:
                out_path.write_bytes(r_img.content)
                print(f"Pixabay related photo saved: {out_path.name} ({query})")
                return out_path
    except Exception as e:
        print(f"Pixabay photo fetch note ({query}): {e}")
    return None


def main():
    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("PIXABAY_API_KEY secret is missing.")

    BG_DIR.mkdir(parents=True, exist_ok=True)
    seen_ids = set()
    saved = 0

    for q_str in QUERIES:
        if saved >= 10:
            break
        url = f"https://pixabay.com/api/videos/?key={api_key}&q={urllib.parse.quote(q_str)}&per_page=8"
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        for hit in resp.json().get("hits", []):
            if saved >= 10:
                break
            vid_id = hit.get("id")
            if vid_id in seen_ids:
                continue
            vids = hit.get("videos", {})
            vurl = (vids.get("medium") or vids.get("small") or {}).get("url")
            if not vurl:
                continue
            seen_ids.add(vid_id)
            raw_p = BG_DIR / f"_tmp_{vid_id}.mp4"
            out_p = BG_DIR / f"pixabay_{saved + 1:02d}.mp4"
            print(f"Downloading {out_p.name} ({q_str})...")
            r_vid = requests.get(vurl, headers=HEADERS, timeout=60)
            r_vid.raise_for_status()
            raw_p.write_bytes(r_vid.content)

            # Standardize to lightweight 720p 24fps 22s clip (~1.5-2.5 MB each)
            subprocess.run(
                [
                    FFMPEG_EXE, "-y", "-t", "22", "-i", str(raw_p),
                    "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1",
                    "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "24", "-pix_fmt", "yuv420p", "-r", "24",
                    str(out_p),
                ],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            raw_p.unlink(missing_ok=True)
            saved += 1
            print(f"Saved {out_p.name} ({out_p.stat().st_size // 1024} KB)")

    print(f"Done! Total new Pixabay backgrounds saved: {saved}")


if __name__ == "__main__":
    main()
