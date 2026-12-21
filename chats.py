J = 'mywatch/app/src/main/java/my/watch/'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

L = J + 'Listener.java'
patch(L, '  static Target latest;\n', '''  static Target latest;
  static final java.util.LinkedHashMap<String, Target> chats = new java.util.LinkedHashMap<>();
''')
patch(L, '      latest.action = a;\n', '''      latest.action = a;
      chats.remove(latest.name);
      chats.put(latest.name, latest);
''')

# "@" lists chats, "@name text" messages that chat
patch(J + 'WatchService.java', '    pending = null;\n', '''    pending = null;
    if (t.startsWith("@")) {
      String[] part = t.substring(1).split(" ", 2);
      java.util.List<String> hits = new java.util.ArrayList<>();
      for (String name : Listener.chats.keySet())
        if (name.toLowerCase().startsWith(part[0].toLowerCase())) hits.add(0, name);
      if (part.length < 2 || hits.size() != 1) {
        notifyWatch(hits.isEmpty() ? "No such chat" : "Chats", String.join(", ", hits));
        return;
      }
      target = Listener.chats.get(hits.get(0));
      t = part[1].trim();
    }
''')
print('Chats added')
