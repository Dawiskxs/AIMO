with open('templates/tab_settings.html', 'r') as f:
    content = f.read()

elements = ['settings-language', 'settings-kokoro-voice', 'settings-piper-voice', 'settings-breeze-voice', 'settings-tts-backend']
for elem in elements:
    if 'id="' + elem + '"' in content:
        print('FOUND: ' + elem)
    else:
        print('MISSING: ' + elem)