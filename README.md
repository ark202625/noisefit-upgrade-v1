# My Watch

Light Android app that turns the Noise ColorFit Pulse 3 music screen into a keyboard and display.
No tracking, no ads. Source is in `mywatch/app/src/main/java/my/watch/`:

- `WatchService`: Bluetooth link, the watch's message protocol, replies, AI, web text, voice
- `Typer`: the watch keyboard (letters, menus, cursor, learned words)
- `Apps`: notepad, game library, saved progress and the log
- `Run`: the side-scrolling game
- `Listener`: reads WhatsApp and Instagram notifications for replies
- `MainActivity`, `SettingsActivity`, `DebugActivity`: the screens

Every push builds an APK: `releases/latest/download/watch.apk`.
