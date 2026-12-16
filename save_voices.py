import json
import urllib.request

manifest_url = 'https://raw.githubusercontent.com/rhasspy/piper/master/src/python_run/piper/voices.json'
with urllib.request.urlopen(manifest_url) as resp:
    voices = json.load(resp)

with open('voices_list.txt', 'w', encoding='utf-8') as f:
    for k in sorted(voices.keys()):
        v = voices[k]
        f.write(f'{k}: {v["language"]["name_english"]} {v["quality"]}\n')

print("Done - saved to voices_list.txt")