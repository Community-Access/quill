// QUILL Player out-of-process COM shell verb. No in-process Explorer extension.
#include <windows.h>
#include <shobjidl.h>
#include <shellapi.h>
#include <shlobj.h>
#include <objbase.h>
#include <array>
#include <atomic>
#include <cstdlib>
#include <cwchar>
#include <memory>
#include <new>
#include <string>
#include <vector>
extern "C" {
#include "cmdline.h"
}
namespace {
constexpr DWORD kMaxItems=128;
constexpr size_t kMaxPath=4096, kMaxCommand=30000;
std::atomic<long> live{0};
struct Verb { GUID id; const wchar_t* action; };
constexpr std::array<Verb,6> verbs{{
 {{0xb876e810,0x49c4,0x4f6c,{0x98,0x06,0x8d,0x84,0xe5,0x45,0x10,0x01}},L"play"},
 {{0xb876e810,0x49c4,0x4f6c,{0x98,0x06,0x8d,0x84,0xe5,0x45,0x10,0x02}},L"next"},
 {{0xb876e810,0x49c4,0x4f6c,{0x98,0x06,0x8d,0x84,0xe5,0x45,0x10,0x03}},L"queue"},
 {{0xb876e810,0x49c4,0x4f6c,{0x98,0x06,0x8d,0x84,0xe5,0x45,0x10,0x04}},L"play-tree"},
 {{0xb876e810,0x49c4,0x4f6c,{0x98,0x06,0x8d,0x84,0xe5,0x45,0x10,0x05}},L"queue-tree"},
 {{0xb876e810,0x49c4,0x4f6c,{0x98,0x06,0x8d,0x84,0xe5,0x45,0x10,0x06}},L"playlist"}
}};
using Paths=std::vector<std::wstring>;
using Dispatch=HRESULT(*)(const wchar_t*,const Paths&);
struct FreeWide { void operator()(wchar_t* p) const { std::free(p); } };
using Line=std::unique_ptr<wchar_t,FreeWide>;
HRESULT limit() { return HRESULT_FROM_WIN32(ERROR_BUFFER_OVERFLOW); }
HRESULT batch(const std::wstring& exe,const wchar_t* action,const Paths& paths,Line& line) {
 if(paths.empty() || paths.size()>kMaxItems) return limit();
 bool known=false; for(auto& v:verbs) if(wcscmp(action,v.action)==0) known=true;
 if(!known || exe.empty()) return E_INVALIDARG;
 std::vector<const wchar_t*> args{exe.c_str(),L"--player-explorer",action,L"--"};
 size_t total=exe.size()+100;
 for(auto& p:paths) {
   if(p.empty() || p.size()>kMaxPath || p.find(L'\0')!=std::wstring::npos ||
      p.find_first_of(L"\r\n")!=std::wstring::npos) return E_INVALIDARG;
   total+=QL_QUOTED_ARG_MAX(p.size()); if(total>2*kMaxCommand) return limit();
   args.push_back(p.c_str());
 }
 line.reset(ql_build_command_line(args.data(),static_cast<int>(args.size())));
 if(!line) return E_OUTOFMEMORY;
 if(wcslen(line.get())>=kMaxCommand) {line.reset();return limit();}
 return S_OK;
}
HRESULT launch(const wchar_t* action,const Paths& paths) {
 std::array<wchar_t,32768> module{};
 DWORD n=GetModuleFileNameW(nullptr,module.data(),static_cast<DWORD>(module.size()));
 if(!n || n>=module.size()) return HRESULT_FROM_WIN32(ERROR_BAD_PATHNAME);
 std::wstring exe(module.data(),n);
 auto i=exe.find_last_of(L"\\/"); if(i==std::wstring::npos || i<2) return E_FAIL;
 std::wstring dir=exe.substr(0,i); exe=dir+L"\\QuillPlayer.exe";
 if(exe.size()<3 || exe[1]!=L':' || exe[2]!=L'\\') return E_ACCESSDENIED;
 UINT drive=GetDriveTypeW(exe.substr(0,3).c_str());
 if(drive!=DRIVE_FIXED && drive!=DRIVE_REMOVABLE) return E_ACCESSDENIED;
 // Reject any reparse-point parent before probing the next component.
 for(size_t boundary=exe.find(L'\\',3);boundary!=std::wstring::npos;
     boundary=exe.find(L'\\',boundary+1)){
   DWORD parent=GetFileAttributesW(exe.substr(0,boundary).c_str());
   if(parent==INVALID_FILE_ATTRIBUTES || !(parent&FILE_ATTRIBUTE_DIRECTORY) ||
      (parent&FILE_ATTRIBUTE_REPARSE_POINT))return E_ACCESSDENIED;
 }
 DWORD attr=GetFileAttributesW(exe.c_str());
 if(attr==INVALID_FILE_ATTRIBUTES || (attr & (FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)))
   return HRESULT_FROM_WIN32(ERROR_FILE_NOT_FOUND);
 Line cmd; HRESULT hr=batch(exe,action,paths,cmd); if(FAILED(hr)) return hr;
 STARTUPINFOW si{}; si.cb=sizeof(si); PROCESS_INFORMATION pi{};
 // Explicit adjacent executable; no shell, PATH search, arbitrary command or elevation.
 if(!CreateProcessW(exe.c_str(),cmd.get(),nullptr,nullptr,FALSE,0,nullptr,dir.c_str(),&si,&pi))
   return HRESULT_FROM_WIN32(GetLastError());
 CloseHandle(pi.hThread); CloseHandle(pi.hProcess); return S_OK;
}
class Command final: public IExecuteCommand, public IObjectWithSelection {
 std::atomic<ULONG> refs{1}; const wchar_t* action; Dispatch dispatch;
 IShellItemArray* selected=nullptr; bool used=false, no_ui=false;
 HRESULT report(HRESULT hr) {
   if(FAILED(hr)&&!no_ui) MessageBoxW(nullptr,
      L"QUILL Player could not receive the complete selection. Use fewer ordinary files or folders. Nothing was sent.",
      L"QUILL Player Explorer",MB_OK|MB_ICONWARNING);
   return hr;
 }
public:
 Command(const wchar_t* a,Dispatch d=launch):action(a),dispatch(d){++live;}
 ~Command(){if(selected)selected->Release();--live;}
 HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid,void** out) override {
   if(!out)return E_POINTER; *out=nullptr;
   if(IsEqualIID(iid,IID_IUnknown)||IsEqualIID(iid,IID_IExecuteCommand))
      *out=static_cast<IExecuteCommand*>(this);
   else if(IsEqualIID(iid,IID_IObjectWithSelection))*out=static_cast<IObjectWithSelection*>(this);
   else return E_NOINTERFACE;
   AddRef();return S_OK;
 }
 ULONG STDMETHODCALLTYPE AddRef()override{return ++refs;}
 ULONG STDMETHODCALLTYPE Release()override{auto left=--refs;if(!left)delete this;return left;}
 HRESULT STDMETHODCALLTYPE SetKeyState(DWORD)override{return S_OK;}
 HRESULT STDMETHODCALLTYPE SetParameters(LPCWSTR)override{return S_OK;}
 HRESULT STDMETHODCALLTYPE SetPosition(POINT)override{return S_OK;}
 HRESULT STDMETHODCALLTYPE SetShowWindow(int)override{return S_OK;}
 HRESULT STDMETHODCALLTYPE SetNoShowUI(BOOL b)override{no_ui=b!=FALSE;return S_OK;}
 HRESULT STDMETHODCALLTYPE SetDirectory(LPCWSTR)override{return S_OK;}
 HRESULT STDMETHODCALLTYPE SetSelection(IShellItemArray* s)override{
   if(!s||used)return E_INVALIDARG;s->AddRef();if(selected)selected->Release();selected=s;return S_OK;
 }
 HRESULT STDMETHODCALLTYPE GetSelection(REFIID iid,void** out)override{
   if(!out)return E_POINTER;*out=nullptr;return selected?selected->QueryInterface(iid,out):E_FAIL;
 }
 HRESULT STDMETHODCALLTYPE Execute()override {
   if(used)return S_FALSE;used=true;
   try {
      if(!selected)return report(E_INVALIDARG);
      DWORD count=0;HRESULT hr=selected->GetCount(&count);
      if(FAILED(hr))return report(hr);if(!count||count>kMaxItems)return report(limit());
      Paths paths;paths.reserve(count);
      for(DWORD i=0;i<count;++i){
        IShellItem* item=nullptr;hr=selected->GetItemAt(i,&item);
        if(FAILED(hr)||!item)return report(FAILED(hr)?hr:E_FAIL);
        PWSTR name=nullptr;hr=item->GetDisplayName(SIGDN_FILESYSPATH,&name);item->Release();
        if(FAILED(hr)||!name){CoTaskMemFree(name);return report(FAILED(hr)?hr:E_FAIL);}
        try{paths.emplace_back(name);}catch(...){CoTaskMemFree(name);throw;}
        CoTaskMemFree(name);
      }
      return report(dispatch(action,paths)); // entire selection or no launch
   }catch(const std::bad_alloc&){return report(E_OUTOFMEMORY);}
    catch(...){return report(E_FAIL);}
 }
};
class Factory final:public IClassFactory{
 std::atomic<ULONG> refs{1};std::atomic<long> locks{0};const wchar_t* action;Dispatch dispatch;
public:
 Factory(const wchar_t* a,Dispatch d):action(a),dispatch(d){}
 ~Factory(){live-=locks.load();}
 HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid,void** out)override{
   if(!out)return E_POINTER;*out=nullptr;
   if(!IsEqualIID(iid,IID_IUnknown)&&!IsEqualIID(iid,IID_IClassFactory))return E_NOINTERFACE;
   *out=static_cast<IClassFactory*>(this);AddRef();return S_OK;
 }
 ULONG STDMETHODCALLTYPE AddRef()override{return ++refs;}
 ULONG STDMETHODCALLTYPE Release()override{auto n=--refs;if(!n)delete this;return n;}
 HRESULT STDMETHODCALLTYPE CreateInstance(IUnknown* outer,REFIID iid,void** out)override{
   if(!out)return E_POINTER;*out=nullptr;if(outer)return CLASS_E_NOAGGREGATION;
   auto* c=new(std::nothrow)Command(action,dispatch);if(!c)return E_OUTOFMEMORY;
   HRESULT hr=c->QueryInterface(iid,out);c->Release();return hr;
 }
 HRESULT STDMETHODCALLTYPE LockServer(BOOL lock)override{
   if(lock){++locks;++live;}else if(locks>0){--locks;--live;}return S_OK;
 }
};
int server(const GUID* test=nullptr,Dispatch dispatch=launch,ULONGLONG idle_limit=30000){
 HRESULT hr=CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED|COINIT_DISABLE_OLE1DDE);
 if(FAILED(hr))return 1;
 std::array<DWORD,verbs.size()> cookies{};bool ready=true;
 for(size_t i=0;i<(test?1:verbs.size());++i){
   auto* f=new(std::nothrow)Factory(test?L"queue":verbs[i].action,dispatch);
   if(!f){ready=false;break;}
   hr=CoRegisterClassObject(test?*test:verbs[i].id,f,CLSCTX_LOCAL_SERVER,
       REGCLS_MULTIPLEUSE|REGCLS_SUSPENDED,&cookies[i]);f->Release();
   if(FAILED(hr)){ready=false;break;}
 }
 UINT_PTR timer=SetTimer(nullptr,1,1000,nullptr);
 if(!timer || (ready&&FAILED(CoResumeClassObjects())))ready=false;
 if(ready){
   ULONGLONG idle=GetTickCount64();MSG msg{};
   while(GetMessageW(&msg,nullptr,0,0)>0){
     if(msg.message==WM_TIMER&&msg.wParam==timer){
       if(live.load()>0)idle=GetTickCount64();
       else if(GetTickCount64()-idle>idle_limit)break;
     }else{TranslateMessage(&msg);DispatchMessageW(&msg);}
   }
 }
 CoSuspendClassObjects();if(timer)KillTimer(nullptr,timer);
 for(DWORD cookie:cookies)if(cookie)CoRevokeClassObject(cookie);
 CoUninitialize();return ready?0:1;
}
#ifdef QUILL_EXPLORER_TEST_MODE
constexpr GUID testid{0x95ef72aa,0x93e1,0x49d3,{0xa7,0x0a,0x0b,0x72,0xc9,0x3f,0x11,0x22}};
Paths expected;int calls=0;std::wstring capture_file;
HRESULT capture(const wchar_t* action,const Paths& paths){
 ++calls;
 if(wcscmp(action,L"queue")||paths!=expected)return E_FAIL;
 Line line;HRESULT hr=batch(L"C:\\Program Files\\QuillPlayer.exe",action,paths,line);
 if(FAILED(hr))return hr;
 int count=0;auto args=CommandLineToArgvW(line.get(),&count);
 bool good=args&&count==static_cast<int>(paths.size()+4)&&wcscmp(args[1],L"--player-explorer")==0;
 for(size_t i=0;good&&i<paths.size();++i)good=paths[i]==args[i+4];
 if(args)LocalFree(args);return good?S_OK:E_FAIL;
}
HRESULT capture_server(const wchar_t* action,const Paths& paths){
 if(wcscmp(action,L"queue")||paths.empty())return E_INVALIDARG;
 // Test-only exclusive fixture report, never compiled in the shipping server.
 Line checked;HRESULT hr=batch(L"C:\\QuillPlayer.exe",action,paths,checked);
 if(FAILED(hr))return hr;
 std::wstring record;for(auto& p:paths){record+=p;record.push_back(L'\0');}
 HANDLE f=CreateFileW(capture_file.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(f==INVALID_HANDLE_VALUE)return HRESULT_FROM_WIN32(GetLastError());
 DWORD size=static_cast<DWORD>(record.size()*sizeof(wchar_t)),wrote=0;
 BOOL ok=WriteFile(f,record.data(),size,&wrote,nullptr);CloseHandle(f);
 return ok&&wrote==size?S_OK:E_FAIL;
}
int selftest(int argc,wchar_t** argv,bool remote){
 if(argc<4)return 2;
 if(FAILED(CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED)))return 3;
 std::vector<PIDLIST_ABSOLUTE> ids;HRESULT hr=S_OK;
 for(int i=2;i<argc&&SUCCEEDED(hr);++i){
   PIDLIST_ABSOLUTE id=nullptr;hr=SHParseDisplayName(argv[i],nullptr,&id,0,nullptr);
   if(SUCCEEDED(hr)){ids.push_back(id);expected.emplace_back(argv[i]);}
 }
 IShellItemArray* array=nullptr;
 if(SUCCEEDED(hr)){
   std::vector<PCIDLIST_ABSOLUTE> ci(ids.begin(),ids.end());
   hr=SHCreateShellItemArrayFromIDLists(static_cast<UINT>(ci.size()),ci.data(),&array);
 }
 for(auto id:ids)CoTaskMemFree(id);
 if(SUCCEEDED(hr)){
   IExecuteCommand* cmd=nullptr;
   if(remote)hr=CoCreateInstance(testid,nullptr,CLSCTX_LOCAL_SERVER,IID_IExecuteCommand,
       reinterpret_cast<void**>(&cmd));
   else cmd=new Command(L"queue",capture);
   if(SUCCEEDED(hr)&&cmd){
     cmd->SetNoShowUI(TRUE);IObjectWithSelection* select=nullptr;
     hr=cmd->QueryInterface(IID_IObjectWithSelection,reinterpret_cast<void**>(&select));
     if(SUCCEEDED(hr)&&select){hr=select->SetSelection(array);select->Release();}
     if(SUCCEEDED(hr))hr=cmd->Execute();
     if(SUCCEEDED(hr)&&(cmd->Execute()!=S_FALSE||(!remote&&calls!=1)))hr=E_FAIL;
     cmd->Release();
   }
 }
 if(array)array->Release();
 Line overflow;Paths many(kMaxItems+1,L"C:\\song.mp3");
 if(SUCCEEDED(hr)&&SUCCEEDED(batch(L"C:\\QuillPlayer.exe",L"queue",many,overflow)))hr=E_FAIL;
 Paths long_paths(100,std::wstring(kMaxPath,L'a'));
 if(SUCCEEDED(hr)&&SUCCEEDED(batch(L"C:\\QuillPlayer.exe",L"queue",long_paths,overflow)))hr=E_FAIL;
 CoUninitialize();return FAILED(hr)?4:0;
}
#endif
} // namespace
int WINAPI wWinMain(HINSTANCE,HINSTANCE,PWSTR,int){
 int argc=0;auto argv=CommandLineToArgvW(GetCommandLineW(),&argc);if(!argv)return 1;
 int result=2;
#ifdef QUILL_EXPLORER_TEST_MODE
 if(argc>=2&&!wcscmp(argv[1],L"--self-test"))result=selftest(argc,argv,false);
 else if(argc>=2&&!wcscmp(argv[1],L"--test-client"))result=selftest(argc,argv,true);
 else if(argc>=3&&!wcscmp(argv[1],L"--test-server")){capture_file=argv[2];result=server(&testid,capture_server,1500);}
 else
#endif
 if(argc>=2&&(!_wcsicmp(argv[1],L"--server")||!_wcsicmp(argv[1],L"-Embedding")||
     !_wcsicmp(argv[1],L"/Embedding")))result=server();
 LocalFree(argv);return result;
}
