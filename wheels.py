J = 'mywatch/app/src/main/java/my/watch/'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

L = J + 'Listener.java'
patch(L, 'String name; Notification.Action action;', 'String name, app; Notification.Action action;')
patch(L, '      chats.remove(latest.name);\n      chats.put(latest.name, latest);\n', '''      latest.app = p;
      String key = p.equals("com.instagram.android") ? latest.name + " (IG)" : latest.name;
      chats.remove(key);
      chats.put(key, latest);
''')

T = J + 'Typer.java'
patch(T, '  Typer(String[] w)', '  Listener.Target chosen;\n  Typer(String[] w)')
patch(T, '    add("clear", "");\n', '''    add("clear", "");
    add("app", "WhatsApp");
    add("app", "Instagram");
''')
patch(T, '        case "space": space(); close(); break;\n', '''        case "space": space(); close(); break;
        case "app":
          String p = val.equals("WhatsApp") ? "com.whatsapp" : "com.instagram.android";
          items.clear(); idx = 0;
          for (Map.Entry<String, Listener.Target> e : Listener.chats.entrySet())
            if (e.getValue().app.equals(p)) items.add(0, new String[]{"chat", e.getKey()});
          while (items.size() > 10) items.remove(10);
          if (items.isEmpty()) add("none", "");
          break;
        case "chat": chosen = Listener.chats.get(val); close(); break;
        case "none": close(); break;
''')
patch(T, '      s = tail(draft, 17) + "["', '      s = (draft.isEmpty() && chosen != null ? "to " + chosen.name + " " : tail(draft, 17)) + "["')
patch(T, '(items.size() - 3)', 'suggestions().size()')
patch(T, '        case "bs": s =', '''        case "app": s = val + " > play=open"; break;
        case "chat": s = val; break;
        case "none": s = "No chats yet"; break;
        case "bs": s =''')

W = J + 'WatchService.java'
patch(W, 'if (typer.draft.isEmpty()) target = Listener.latest;', 'if (typer.draft.isEmpty() && typer.chosen == null) target = Listener.latest;')
patch(W, '          String sent = typer.press(d[8]);\n', '''          String sent = typer.press(d[8]);
          if (typer.chosen != null) target = typer.chosen;
          if (sent != null) typer.chosen = null;
''')
print('Name wheels added')
