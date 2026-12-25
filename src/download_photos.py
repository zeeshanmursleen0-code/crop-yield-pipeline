"""
download_photos.py  -  download the crop photos used by the web app (needs internet).

    python src/download_photos.py

Photos come from Wikimedia Commons and are saved in webapp/public/photos/ so that the app
does not depend on any other website while it runs. Run it once, then commit the folder.
Every photo has its own licence and author: the links are written to photos/CREDITS.txt
and the app shows a credit line in its footer.
"""

import sys
import urllib.parse
import urllib.request
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "webapp" / "public" / "photos"
# Wikimedia asks every program to identify itself with a User-Agent
HEADERS = {"User-Agent": "CropRevenueAdvisorStudentProject/1.0 (university course project)"}

WHEAT_COMBINE = "Combine harvester cutting wheat at Arbuthnott, Aberdeenshire - geograph.org.uk - 8117522.jpg"

# name used by the app -> (width in pixels, [Commons file names to try, in order])
PHOTOS = {
    "hero": (1600, [WHEAT_COMBINE]),
    "banner": (1600, ["Corn Fields, Iowa Farm 7-13 (15277889101).jpg"]),
    "corn": (800, ["Corn fields Iowa.JPG"]),
    "soybeans": (800, ["Soybean Field (9620649299).jpg"]),
    "wheat": (800, [WHEAT_COMBINE]),
    "rice": (800, ["Green rice field during the monsoon.jpg"]),
    "potatoes": (800, ["Potato field (17625549781).jpg"]),
    "peanuts": (800, ["Peanut 9417.jpg", "ARS peanuts.jpg"]),
    "sorghum": (800, ["Sorghum field in Mexico.jpg"]),
    "barley": (800, ["Barley field.jpg"]),
    "oats": (800, ["Oats in a field.jpg"]),
}


def download(file_name, width):
    quoted = urllib.parse.quote(file_name.replace(" ", "_"))
    url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{quoted}?width={width}"
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    if len(data) < 2000:
        raise ValueError(f"only {len(data)} bytes")
    return data


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    credits, failed = [], []
    for name, (width, candidates) in PHOTOS.items():
        for file_name in candidates:
            try:
                (OUT_DIR / f"{name}.jpg").write_bytes(download(file_name, width))
                page = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(file_name.replace(" ", "_"))
                credits.append(f"{name}.jpg  <-  {page}")
                print(f"OK    {name}.jpg  <-  {file_name}")
                break
            except Exception as error:  # try the next candidate, then move on
                print(f"FAIL  {name}.jpg  <-  {file_name}  ({error})")
        else:
            failed.append(name)
    (OUT_DIR / "CREDITS.txt").write_text(
        "Photos from Wikimedia Commons. Authors and licences are on each page below.\n"
        "Soybean photo: credit United Soybean Board.\n\n" + "\n".join(credits) + "\n")
    print(f"\n{len(credits)} photos saved in {OUT_DIR}")
    if failed:
        print("Missing (the app shows a plain coloured tile instead):", ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
