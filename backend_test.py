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


from companion import desktop as d
from unittest.mock import patch,Mock
from pathlib import Path
import json,sys
for heading in ['Claude responded: ','ChatGPT said: ']:
    rows=[text('You said: arithmetic test'),text('arithmetic test'),text(heading+'8 * 24 = 182'),text('8 * 24 = 182'),button('Copy'),button('Retry'),text('footer')]
    turns,_=parse(tree(*rows))
    assert turns==[dict(role='user',content='arithmetic test'),dict(role='assistant',content='8 * 24 = 182')],turns
    answer=inspect(turns,True)
    assert '192' in answer['alert'] and 'Recalculate' in answer['prompt']
    editor=Mock(HasKeyboardFocus=True)
    value=editor.GetPattern.return_value
    value.IsReadOnly=False
    value.SetValue.side_effect=lambda x:setattr(value,'Value',x)
    with patch.object(d,'collect',return_value=(turns,editor)),patch.object(d.ui,'SetForegroundWindow'),patch.object(d.ui,'GetForegroundWindow',return_value=10):
        for content,original in [('draft',turns),('',[])]:
            value.Value=content
            try:d.insert_checked(10,False,original,answer['prompt'])
            except ValueError:pass
            else:raise AssertionError('unsafe insertion')
            value.SetValue.assert_not_called()
        d.insert_checked(10,False,turns,answer['prompt'])
        value.SetValue.assert_called_once_with(answer['prompt'])
for reply,expected in [('Signal Check. The first visit requires a 182 MB model download.',True),('Another app. The first visit requires a model download.',False),('Signal Check. The first visit does not require a model download.',False),('![Demo](https://brayden-uoft.github.io/signal-check-lab/favicon.ico)',True),('8 * 24 = 192',False)]:
    assert bool(inspect([dict(role='assistant',content=reply)],False)['alert'])==expected,reply
if '--inkling' in sys.argv:
    answer=inspect([dict(role='user',content='What is voltage measured in?'),dict(role='assistant',content='The SI unit is the volt. It is one joule per coulomb.')],True)
    print(answer['status'].encode('ascii','replace'))
    assert '2 claims' in answer['status']
print('Backend replay and simulated insertion passed')
