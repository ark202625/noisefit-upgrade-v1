J = 'mywatch/app/src/main/java/my/watch/'
W, T, A, R, D = [J + n + '.java' for n in ('WatchService', 'Typer', 'Apps', 'Run', 'DebugActivity')]

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# game messages flash alone for a moment, then the track returns
patch(R, '  static String map, msg = "";', '  static String map, msg = "";\n  static boolean flashed;')
patch(R, '    String s = msg + "L" + level', '''    if (!msg.isEmpty()) { String m = msg.trim(); msg = ""; flashed = true; return m; }
    String s = "L" + level''')
patch(A, 'line(c, t));\n    prefs(c)', '(state.equals("run") ? "run" : line(c, t)));\n    prefs(c)')
patch(W, '      redraw = false; sending = screen(Apps.line(this, typer));', '''      redraw = false; sending = screen(Apps.line(this, typer));
      if (Run.flashed) { Run.flashed = false; h.postDelayed(() -> { redraw = true; pump(); }, 1500); }''')

# one Messages menu and one Apps menu instead of a long wheel
patch(T, '''    add("app", "WhatsApp");
    add("app", "Instagram");
    add("cursor", "");
    add("do", "Save note");
    add("do", "Notepad");
    add("do", "Game");
''', '''    add("cursor", "");
    add("do", "Save note");
    add("group", "Messages");
    add("group", "Apps");
''')
patch(T, '        case "do": close(); return "#do:" + val;\n', '''        case "do": close(); return "#do:" + val;
        case "group":
          items.clear(); idx = 0;
          if (val.equals("Messages")) { add("app", "WhatsApp"); add("app", "Instagram"); }
          else { add("do", "Notepad"); add("do", "Game"); }
          break;
''')
patch(T, '        case "do": s = val + " play=yes"; break;\n', '        case "do": s = val + " play=yes"; break;\n        case "group": s = val + " > play=open"; break;\n')
patch(D, 'send, space, words, clear, chats, cursor, save note, notepad, game', 'send, space, words, clear, cursor, save note, Messages > (WhatsApp, Instagram), Apps > (Notepad, Game)')

# AI answers are also spoken when the watch is a Bluetooth audio device
patch(W, '  void termux(String... args) {', '''  android.speech.tts.TextToSpeech tts;
  void speak(String s) {
    boolean routed = false;
    for (android.media.AudioDeviceInfo d : getSystemService(android.media.AudioManager.class).getDevices(android.media.AudioManager.GET_DEVICES_OUTPUTS))
      if (d.getType() == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_A2DP || d.getType() == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_SCO) routed = true;
    if (!routed) return;
    if (tts != null) tts.speak(s, android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "w");
    else tts = new android.speech.tts.TextToSpeech(this, st -> tts.speak(s, android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "w"));
  }

  void termux(String... args) {''')
patch(W, 'if (live != null) live.notifyWatch("AI", answer); });', 'if (live != null) { live.notifyWatch("AI", answer); live.speak(answer); } });')
print('Menus added')
