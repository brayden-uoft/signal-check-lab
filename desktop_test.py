from companion.desktop import parse,inspect
from types import SimpleNamespace as Obj
def tree(*rows):
    elements=[Obj(CachedControlType=k,CachedName=n,CachedClassName=c) for k,n,c in rows]
    return Obj(Length=len(elements),GetElement=elements.__getitem__)
def text(s):return (50020,s,'')
def button(s):return (50000,s,'')
def group(s):return (50026,'',s)
for rows in [
 [group('thread-scroll-container'),text('Budget is 45 USD'),button('Copy message'),button('Edit message'),text('Budget is 54 USD'),button('Copy message')],
 [group('user-message'),text('Budget is 45 USD'),group('font-claude-response'),text('Budget is 54 USD'),button('Copy')],
 [text('You said:'),text('Budget is 45 USD'),text('ChatGPT said:'),text('Budget is 54 USD')]
]:
    turns,_=parse(tree(text('sidebar'),*rows))
    assert [x['role'] for x in turns]==['user','assistant'],turns
    assert 'Possible change' in inspect(turns,False)['alert']
    assert not parse(tree(*rows,button('Stop generating')))[0]
assert not parse(tree(text('sidebar')))[0]
assert '192' in inspect([dict(role='assistant',content='8 * 24 = 182')],True)['alert']
print('Desktop fixtures passed')

# Exercise real Tk controls and Node checker against a simulated empty editor.
from companion import desktop as d
from unittest.mock import patch
class Draft:
    IsReadOnly=False
    Value=''
    HasKeyboardFocus=True
    def SetFocus(self):pass
    def GetPattern(self,_):return self
    def SetValue(self,value):self.Value=value
editor=Draft()
root=d.tk.Tk()
root.withdraw()
def widgets(parent):
    for child in parent.winfo_children():
        yield child
        yield from widgets(child)
def check():
    buttons={w.cget('text'):w for w in widgets(root) if isinstance(w,d.tk.Button)}
    if not buttons['Insert prompt'].winfo_manager() or not buttons['Insert prompt'].master.winfo_manager():
        root.after(100,check);return
    editor.Value='unsent'
    buttons['Insert prompt'].invoke()
    if editor.Value!='unsent':root.destroy();return
    editor.Value=''
    buttons['Insert prompt'].invoke()
    root.destroy()
root.after(100,check)
root.after(12000,root.destroy)
with patch.object(d.tk,'Tk',return_value=root),patch.object(d.ui,'GetForegroundWindow',return_value=99),patch.object(d.ui,'SetForegroundWindow'),patch.object(d.ui,'ControlFromHandle'),patch.object(d,'identify',return_value='claude.exe'),patch.object(d,'collect',return_value=([dict(role='assistant',content='8 * 24 = 182')],editor)):
    d.launch()
assert 'Recalculate' in editor.Value,editor.Value
print('Window alert, existing draft protection and insert passed with simulated editor')
