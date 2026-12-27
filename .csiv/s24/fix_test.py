from pathlib import Path
p = Path('/mnt/d/forWorkbuddy/spatial-ai/tests/test_gis.cpp')
s = p.read_text(encoding='utf-8')
old = '      " 12 ,CCC,large_airport,\\"Trailing Columns\\",-10.5,0.25,ignored,extra\\n";'
new = ('      "\\"Extra Row\\",13,0,DDD,0,0,ignored\\n"\n'
       '      "\\"Gamma Field\\",12,0.25,CCC,-10.5,large_airport\\n";')
if old in s:
    s = s.replace(old, new)
s = s.replace('    CHECK(third.name == "Trailing Columns");', '    CHECK(third.name == "Gamma Field");')
p.write_text(s, encoding='utf-8', newline='\n')
print('patched')