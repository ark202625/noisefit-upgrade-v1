J = 'mywatch/app/src/main/java/my/watch/'
W, T, A, U = [J + n + '.java' for n in ('WatchService', 'Typer', 'Apps', 'MainActivity')]

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# spoken answers are OFF until you switch them on from Apps > Voice
patch(T, 'else { add("do", "Notepad"); add("do", "Game"); }', 'else { add("do", "Notepad"); add("do", "Game"); add("do", "Voice"); }')
patch(A, '    else if (what.equals("Exit")) leave(t);\n', '''    else if (what.equals("Exit")) leave(t);
    else if (what.equals("Voice")) {
      boolean on = !prefs(c).getBoolean("speak", false);
      prefs(c).edit().putBoolean("speak", on).apply();
      if (WatchService.live != null) WatchService.live.notifyWatch("Voice", on ? "Spoken answers ON" : "Spoken answers OFF");
    }
''')
patch(W, '  void speak(String s) {\n    boolean routed = false;', '''  void speak(String s) { speak(s, false); }

  void audioTest() {
    for (android.media.AudioDeviceInfo d : getSystemService(android.media.AudioManager.class).getDevices(android.media.AudioManager.GET_DEVICES_OUTPUTS))
      Apps.log(this, "audio out type " + d.getType() + " " + d.getProductName());
    speak("Audio test", true);
  }

  void speak(String s, boolean force) {
    if (!force && !getSharedPreferences("apps", 0).getBoolean("speak", false)) return;
    boolean routed = false;''')
patch(W, '    if (!routed) return;\n', '    if (!routed) { if (force) notifyWatch("Audio", "Watch is not a Bluetooth audio device"); return; }\n')
patch(U, '    log = new TextView(this);', '    button(l, "Audio test", () -> { if (WatchService.live != null) WatchService.live.audioTest(); });\n    log = new TextView(this);')

# list everything the watch exposes, to the Debug log, so we can identify it
patch(W, '            String u = c.getUuid().toString();\n', '            String u = c.getUuid().toString();\n            Apps.log(WatchService.this, "char " + u + " props " + c.getProperties());\n')
print('Voice added')
