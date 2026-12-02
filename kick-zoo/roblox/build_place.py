"""Assemble roblox/src into KickZoo.rbxlx, a Roblox place file that opens in Roblox Studio.

    python3 build_place.py

(Same layout as default.project.json, so `rojo build -o KickZoo.rbxlx` works too.)
"""
import os
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
_ref = [0]


def ref():
    _ref[0] += 1
    return "RBX%08X" % _ref[0]


def source(path):
    with open(os.path.join(SRC, path), encoding="utf-8") as f:
        text = f.read()
    # a CDATA section cannot contain "]]>"; split it if it ever appears
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def item(cls, name, children="", src=None):
    props = '<string name="Name">%s</string>' % escape(name)
    if src is not None:
        props += '<ProtectedString name="Source">%s</ProtectedString>' % source(src)
    return '<Item class="%s" referent="%s"><Properties>%s</Properties>%s</Item>\n' % (cls, ref(), props, children)


def main():
    shared = "".join(
        item("ModuleScript", os.path.splitext(f)[0], src="shared/" + f)
        for f in sorted(os.listdir(os.path.join(SRC, "shared"))) if f.endswith(".lua"))
    tree = (
        item("Workspace", "Workspace")
        + item("ReplicatedStorage", "ReplicatedStorage", item("Folder", "KickZoo", shared))
        + item("ServerScriptService", "ServerScriptService",
               item("Script", "KickZooServer", src="server/KickZooServer.server.lua"))
        + item("StarterPlayer", "StarterPlayer",
               item("StarterPlayerScripts", "StarterPlayerScripts",
                    item("LocalScript", "KickZooClient", src="client/KickZooClient.client.lua")
                    + item("LocalScript", "KickZooExtras", src="client/KickZooExtras.client.lua")
                    + item("LocalScript", "KickZooAmbient", src="client/KickZooAmbient.client.lua")))
    )
    xml = ('<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
           'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">\n'
           '<External>null</External>\n<External>nil</External>\n' + tree + '</roblox>\n')
    out = os.path.join(HERE, "KickZoo.rbxlx")
    with open(out, "w", encoding="utf-8") as f:
        f.write(xml)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
