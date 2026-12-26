"""Windows UI Automation preview. Runs only while this window is open."""
import tkinter as tk
from pathlib import Path
import json, subprocess, threading, queue,sys
import uiautomation as ui
HOME=Path(__file__).resolve().parent
ALLOWED={'chatgpt.exe','claude.exe'}
def identify(win):
    pid=win.ProcessId
    return next((p.exeName.lower() for p in ui.GetProcesses() if p.pid==pid and p.exeName.lower() in ALLOWED),None)
def collect(hwnd,selection=False):
    w=ui.ControlFromHandle(hwnd)
    if not identify(w):return [],None
    a=ui.uiautomation._AutomationClient.instance().IUIAutomation
    cache=a.CreateCacheRequest()
    for prop in [30003,30005,30012,30022]:cache.AddProperty(prop)
    items=w.Element.FindAllBuildCache(4,a.CreateTrueCondition(),cache)
    return parse(items,selection)
def parse(items,selection=False):
    parts=[];editors=[];turns=[];inside=False;role='';copied=False;choice=''
    def flush(who):
        nonlocal role,copied
        if parts and who:turns.append(dict(role=who,content='\n'.join(parts)))
        parts.clear();role='';copied=False
    for i in range(items.Length):
        e=items.GetElement(i)
        kind=e.CachedControlType
        css=e.CachedClassName or ''
        name=e.CachedName or ''
        if name.startswith(('You said: ', 'Claude responded: ', 'ChatGPT said: ')) and kind!=50000:
            if parts:flush(role or 'context')
            inside=True;role='user' if name.startswith('You') else 'assistant'
            continue
        if kind==50004 and 'ProseMirror' in css and not e.CachedIsOffscreen:
            editors.append(ui.Control.CreateControlFromElement(e));inside=False
        if kind==50030 and selection:
            try:
                pattern=ui.Control.CreateControlFromElement(e).GetPattern(ui.PatternId.TextPattern)
                for r in pattern.GetSelection():
                    text=r.GetText(-1).strip()
                    if text:choice=text
            except Exception:pass
        if kind==50000 and name in ('Stop generating','Stop response','Stop streaming'):return [],None
        if any(x in css for x in ['thread-scroll-container','conversation-content','chat-messages']):
            inside=True;parts.clear()
        if 'font-claude-response' in css or 'user-message' in css or name in ['You said:','ChatGPT said:','Claude said:']:
            if parts:flush(role or 'context')
            inside=True
            role='user' if 'user-message' in css or name=='You said:' else 'assistant'
            if name in ['You said:','ChatGPT said:','Claude said:']:continue
        if not inside:continue
        if kind==50020 and name.strip():
            if copied and parts:flush(role or 'context')
            parts.append(name)
        if kind==50000:
            if name=='Copy message' and not role:role='assistant' if turns and turns[-1]['role']=='user' else 'context'
            if name in ('Copy message','Copy'):copied=True
            if name in ('Edit message','Edit prompt','Edit'):flush('user')
            if name in ('Good response','Bad response','Good answer','Bad answer','Read aloud','Retry','Regenerate','Thumbs up','Thumbs down'):flush('assistant')
    if role:flush(role)
    elif parts and not turns:flush('context')
    # An unknown final block could be a new user prompt. Do not reuse a stale reply.
    if not selection and turns and turns[-1]['role']=='context':return [],None
    if selection:
        if not choice:return [],None
        turns.append(dict(role='assistant',content=choice))
    return turns,editors[0] if len(editors)==1 else None
def inspect(turns,use_model):
    data=dict(history=turns[:-1],reply=turns[-1]['content'],model=use_model)
    run=subprocess.run(['node','desktop.cjs'],cwd=HOME,input=json.dumps(data).encode(),stdout=subprocess.PIPE,timeout=240,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    return json.loads(run.stdout)
def insert_checked(h,manual,original,text):
    turns,ed=collect(h,manual)
    if not ed or turns!=original:raise ValueError()
    value=ed.GetPattern(ui.PatternId.ValuePattern)
    if value.IsReadOnly or value.Value.strip():raise ValueError()
    ui.SetForegroundWindow(h);ed.SetFocus()
    if ui.GetForegroundWindow()!=h or not ed.HasKeyboardFocus or value.Value.strip():raise ValueError()
    value.SetValue(text)
    if value.Value.strip()!=text:raise ValueError()
def launch():
    root=tk.Tk()
    root.attributes('-topmost',True)
    root.title('Signal Check')
    bg='#f5f8f7';ink='#142f30';accent='#00685b'
    root.configure(bg=bg,padx=16,pady=12)
    root.resizable(False,False)
    head=tk.Frame(root,bg=bg);head.pack(fill='x')
    tk.Label(head,text='Signal Check',font=('Segoe UI',13,'bold'),fg=ink,bg=bg).pack(side='left')
    state=tk.StringVar(value='Waiting for ChatGPT or Claude…')
    paused=tk.BooleanVar();model=tk.BooleanVar(value=True)
    for title,var in [('Pause',paused),('Inkling',model)]:
        tk.Checkbutton(head,text=title,variable=var,bg=bg,fg=accent,font=('Segoe UI',10)).pack(side='right')
    tk.Label(root,textvariable=state,wraplength=330,justify='left',anchor='w',font=('Segoe UI',10),bg=bg,fg=ink,pady=9).pack(fill='x')
    controls=tk.Frame(root,bg=bg);controls.pack(fill='x')
    def action(row,title,fn,primary=False):
        tk.Button(row,text=title,command=fn,relief='flat',font=('Segoe UI',10),padx=9,pady=5,bg=accent if primary else '#e1eeea',fg='white' if primary else ink).pack(side='left',expand=True,fill='x',padx=2)
    panel=tk.Frame(root,bg=bg)
    info=tk.StringVar()
    tk.Label(panel,textvariable=info,bg=bg,pady=8,fg='#9b4223',wraplength=360,justify='left').pack()
    draft=tk.Text(panel,width=43,height=8,wrap='word',font=('Segoe UI',10));draft.pack(padx=7,pady=6)
    events=queue.Queue();target=None;last=None;candidate=None;busy=False;current=None
    def dismiss():
        nonlocal target
        panel.pack_forget();target=None;state.set('Watching active chat')
    def copy():
        root.clipboard_clear();root.clipboard_append(draft.get('1.0','end-1c'));state.set('Copied. Paste when ready.')
    def insert():
        if not target or not target[0]:state.set("Use Copy for clipboard reviews.");return
        h,manual,original=target
        try:
            insert_checked(h,manual,original,draft.get('1.0','end-1c').strip())
            dismiss();state.set('Inserted for your review. Nothing sent.')
        except Exception:state.set('Check the chat and draft. Use Copy if needed.')
    def evaluate(h,manual,use,prev,seen):
        try:
            with ui.UIAutomationInitializerInThread():
                turns,ed=collect(h,manual)
                if not turns or turns[-1]['role']!='assistant':
                    events.put((None,None,'No completed reply · '+str(len(turns))+' blocks · '+('editor' if ed else 'no editor')+''));return
                key=(h,manual,turns)
                if not manual and (key==seen or key!=prev):
                    events.put((key,None,'Already checked' if key==seen else 'Waiting for stable text…'));return
                result=inspect(turns,use)
                events.put((key,result,''))
        except Exception:events.put((None,None,'Review unavailable. Check Node, selection or app access.'))
    def scan(manual=False):
        nonlocal busy,current
        if paused.get() or busy or target:return
        if not manual:
            h=ui.GetForegroundWindow()
            if not h or not identify(ui.ControlFromHandle(h)):return
            current=h
        if not current:state.set('Focus ChatGPT or Claude first.');return
        if manual:state.set('Reviewing selection…')
        busy=True
        threading.Thread(target=evaluate,args=(current,manual,model.get(),candidate,last),daemon=True).start()
    def poll():
        nonlocal busy,target,candidate,last
        try:
            if not events.empty():
                key,res,msg=events.get();busy=False;candidate=key
                if res and not paused.get():
                    last=None if 'offline' in res['status'] else key
                    state.set(res['status']+' · '+str(len(key[2]))+' loaded blocks')
                    if res['alert']:
                        target=key;info.set(res['alert'][:290]);draft.delete('1.0','end');draft.insert('1.0',res['prompt']);panel.pack()
                elif msg and msg!='Already checked':state.set(msg)
            elif not paused.get():scan()
            if paused.get():state.set('Paused')
        except Exception:state.set('Waiting for a supported app')
        finally:root.after(2200,poll)
    action(controls,'Review selection',lambda:scan(True),True)
    def pasted():
        nonlocal busy
        if busy or target or paused.get():return
        try:text=root.clipboard_get().strip()
        except tk.TclError:return
        if not text:return
        busy=True;use=model.get();state.set('Reviewing copied reply…')
        def review():
            try:
                turns=[dict(role='assistant',content=text)]
                events.put(((None,True,turns),inspect(turns,use),''))
            except Exception:events.put((None,None,'Could not review clipboard text.'))
        threading.Thread(target=review,daemon=True).start()
    action(controls,'Check clipboard',pasted)
    for title,fn in [('Insert prompt',insert),('Copy',copy),('Dismiss',dismiss)]:
        action(panel,title,fn,title=='Insert prompt')
    root.update_idletasks()
    root.geometry('-%d+%d'%(24,max(8,root.winfo_screenheight()-620)))
    root.after(500,poll);root.mainloop()
if __name__=='__main__':
    if '--probe' in sys.argv:
        for win in ui.GetRootControl().GetChildren():
            app=identify(win)
            if app:
                turns,ed=collect(win.NativeWindowHandle)
                print(app,len(turns),'blocks, editor',bool(ed))
        print(inspect([dict(role='assistant',content='8 * 24 = 182')],False)['alert'])
    else:launch()
