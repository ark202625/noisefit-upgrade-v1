J = 'mywatch/app/src/main/java/my/watch/'
T = J + 'Typer.java'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# draft = text left of the cursor, after = text right of it
patch(T, '  Listener.Target chosen;\n', '  Listener.Target chosen;\n  String after = "";\n')
patch(T, 'String t = draft.trim(); draft = "";', 'String t = (draft + after).trim(); draft = after = "";')
patch(T, 'case "clear": draft = "";', 'case "clear": draft = after = "";')
patch(T, '    add("app", "Instagram");\n', '    add("app", "Instagram");\n    add("cursor", "");\n')
patch(T, '        case "bs": if', '        case "cursor": mode = \'C\'; break;\n        case "bs": if')
patch(T, "    if (mode == 'L') {\n      List<String> r", '''    if (mode == 'C') {
      if (code == 3) {
        if (!draft.isEmpty()) { after = tail(draft, 1) + after; draft = draft.substring(0, draft.length() - 1); }
      } else if (code == 4) {
        if (!after.isEmpty()) { draft += after.charAt(0); after = after.substring(1); }
      } else close();
      return null;
    }
    if (mode == 'L') {
      List<String> r''')

s = open(T).read()
if 'String k = ' not in s:
    a = s.index('      s = (draft.isEmpty() && chosen != null')
    b = s.index('\n', a)
    s = s[:a] + '''      String k = "[" + (c.equals("SP") ? "_" : c) + "]";
      if (chosen != null && draft.isEmpty() && after.isEmpty()) s = k + " to " + chosen.name;
      else if (after.isEmpty()) s = tail(draft, 17) + k + (suggestions().isEmpty() ? "" : " +");
      else s = tail(draft, 12) + k + after;''' + s[b:]
    open(T, 'w').write(s)

patch(T, "    String s;\n    if (mode == 'L') {", '''    String s;
    if (mode == 'C') {
      s = "<> " + tail(draft, 11) + "|" + after;
      return s.substring(0, Math.min(26, s.length()));
    }
    if (mode == 'L') {''')
patch(T, '        case "none": s =', '        case "cursor": s = "MOVE CURSOR play=yes"; break;\n        case "none": s =')
patch(J + 'WatchService.java', 'typer.draft.isEmpty() &&', '(typer.draft + typer.after).isEmpty() &&')

# every build becomes a release with a fixed download link
open('.github/workflows/build.yml', 'w').write('''name: apk
on: [push, workflow_dispatch]
permissions:
  contents: write
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: 17 }
      - uses: gradle/actions/setup-gradle@v4
        with: { gradle-version: '8.9' }
      - run: gradle assembleDebug
        working-directory: mywatch
      - run: |
          cp mywatch/app/build/outputs/apk/debug/app-debug.apk watch.apk
          gh release create build-${{ github.run_number }} watch.apk --latest --title "Build ${{ github.run_number }}" --notes "$GITHUB_SHA"
        env:
          GH_TOKEN: ${{ github.token }}
''')
print('Fixed')
