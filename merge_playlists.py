
import urllib.request
import urllib.parse
import json

# GitHub repository settings
OWNER = "PRTSTREAM"
REPO = "prt-m3u-playlists"
BRANCH = "main"
FOLDER = "playlists"

API_URL = (
    f"https://api.github.com/repos/{OWNER}/{REPO}"
    f"/git/trees/{BRANCH}?recursive=1"
)

def get_playlist_urls():
    print("Scanning GitHub repository...")

    req = urllib.request.Request(
        API_URL,
        headers={
            "User-Agent": "PRT-Playlist-Merger",
            "Accept": "application/vnd.github+json"
        }
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    if data.get("truncated"):
        raise Exception("GitHub tree response is incomplete!")

    playlist_urls = []

    for item in data.get("tree", []):
        path = item.get("path", "")

        if (
            item.get("type") == "blob"
            and path.startswith(FOLDER + "/")
            and path.lower().endswith((".m3u", ".m3u8"))
        ):
            encoded_path = urllib.parse.quote(path, safe="/")

            raw_url = (
                f"https://raw.githubusercontent.com/"
                f"{OWNER}/{REPO}/{BRANCH}/{encoded_path}"
            )

            playlist_urls.append(raw_url)

    print(f"Found {len(playlist_urls)} playlists!")

    return playlist_urls


def merge_m3u():
    playlist_urls = get_playlist_urls()
    merged_items = []

    for index, url in enumerate(playlist_urls, 1):
        try:
            print(f"[{index}/{len(playlist_urls)}] Fetching: {url}")

            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(req, timeout=30) as response:
                content = response.read().decode(
                    "utf-8-sig", errors="ignore"
                )

            current_entry = []

            def save_entry():
                if current_entry:
                    merged_items.append("\n".join(current_entry))
                    current_entry.clear()

            for line in content.splitlines():
                line = line.strip()

                if not line or line == "#EXTM3U":
                    continue

                if line.startswith("#EXTINF:"):
                    save_entry()
                    current_entry.append(line)

                elif current_entry:
                    current_entry.append(line)

                    if not line.startswith("#"):
                        save_entry()

                elif not line.startswith("#"):
                    merged_items.append(line)

            save_entry()

        except Exception as e:
            print(f"Error: {e}")

    final_content = (
        "#EXTM3U\n"
        + "\n".join(merged_items)
        + "\n"
    )

    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write(final_content)

    print("\n================================")
    print("PRT PLAYLIST MERGER COMPLETED")
    print("================================")
    print(f"Total source playlists: {len(playlist_urls)}")
    print(f"Total entries: {len(merged_items)}")
    print("Output: playlist.m3u")


if __name__ == "__main__":
    merge_m3u()
