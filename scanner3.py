
import re
import os
import time
import urllib.request

HOST = "https://karelia.minedu.ru"
OUT = "diary_scan3"
MAX_SIZE = 8 * 1024 * 1024

os.makedirs(OUT, exist_ok=True)

modules = {
    "Main": "/diary/mfDiaryMain/DiaryMainRemoteEntry.js",
    "Personal": "/diary/mfDiaryPersonal/DiaryPersonalRemoteEntry.js"
}

report = []
files = []

def download(path):
    req = urllib.request.Request(
        HOST + path,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept-Encoding": "identity"
        }
    )

    with urllib.request.urlopen(req, timeout=30) as r:
        if r.status != 200:
            return None
        data = r.read(MAX_SIZE + 1)

    if len(data) > MAX_SIZE:
        return None

    return data

for module, remote_path in modules.items():
    print("\nMODULE:", module)

    try:
        remote = download(remote_path)

        if not remote:
            print("REMOTE ENTRY FAILED")
            continue

        source = remote.decode("utf-8", errors="replace")

        pattern = (
            r'chunk\.diary' + module +
            r'\."\s*\+\s*\{(.*?)\}'
        )

        match = re.search(pattern, source, re.S)

        if not match:
            print("CHUNK MAP NOT FOUND")
            report.append(module + ": map not found")
            continue

        chunks = re.findall(
            r'(\d+)\s*:\s*["\']([a-f0-9]{8,})["\']',
            match.group(1),
            re.I
        )

        print("CHUNKS FOUND:", len(chunks))

        for number, (chunk_id, hash_value) in enumerate(chunks, 1):
            filename = (
                "chunk.diary" + module +
                "." + hash_value + ".js"
            )

            path = (
                "/diary/mfDiary" + module +
                "/" + filename
            )

            print(number, "/", len(chunks), path)

            try:
                data = download(path)

                if not data:
                    print("FAILED")
                    continue

                with open(
                    os.path.join(OUT, filename),
                    "wb"
                ) as f:
                    f.write(data)

                files.append(path)
                text = data.decode("utf-8", errors="replace")

                terms = [
                    "/api/",
                    "homework",
                    "schedule",
                    "lesson",
                    "attachment",
                    "filePath",
                    "timetable",
                    "useCustomSwr",
                    "useUrlWithStandPrefix",
                    "API_EJ_CORE",
                    "API_EJ_FAMILY"
                ]

                for term in terms:
                    matches = list(
                        re.finditer(re.escape(term), text, re.I)
                    )

                    for m in matches[:3]:
                        a = max(0, m.start() - 180)
                        b = min(len(text), m.end() + 300)

                        report.append(
                            "\nFILE: " + path +
                            "\nTERM: " + term +
                            "\n" + text[a:b].replace("\n", " ")
                        )

                print("SIZE:", len(data))

            except Exception as e:
                print("ERROR:", str(e)[:150])

            time.sleep(0.15)

    except Exception as e:
        print("MODULE ERROR:", str(e)[:200])

with open(
    os.path.join(OUT, "files.txt"),
    "w",
    encoding="utf-8"
) as f:
    f.write("\n".join(files))

with open(
    os.path.join(OUT, "report.txt"),
    "w",
    encoding="utf-8"
) as f:
    f.write("\n".join(report))

print("\nSCAN FINISHED")
print("DOWNLOADED:", len(files))
print("REPORT ENTRIES:", len(report))

