"""Modern Explorer-style Windows *folder* chooser via native Shell COM.

No PowerShell, WinForms, tkinter, extra packages, or user-specific paths.
Called only in a separate Windows process with its own STA COM apartment.
"""
import ctypes
import sys
import uuid
from pathlib import Path

FOS_PICKFOLDERS = 0x00000020
FOS_FORCEFILESYSTEM = 0x00000040
SIGDN_FILESYSPATH = 0x80058000
CLSCTX_INPROC_SERVER = 0x1
COINIT_APARTMENTTHREADED = 0x2
ERROR_CANCELLED = 0x800704C7

class GUID(ctypes.Structure):
    _fields_ = [
        ('Data1', ctypes.c_uint32),
        ('Data2', ctypes.c_uint16),
        ('Data3', ctypes.c_uint16),
        ('Data4', ctypes.c_ubyte * 8),
    ]

    @classmethod
    def parse(cls, value):
        return cls.from_buffer_copy(uuid.UUID(value).bytes_le)


def _ok(hr, operation):
    if (hr & 0x80000000) != 0:
        raise OSError(f'{operation}: HRESULT 0x{hr & 0xFFFFFFFF:08X}')


def _invoke(pointer, method_index, argtypes, *args):
    """Call an IUnknown-derived COM vtable slot with Windows stdcall."""
    table = ctypes.cast(pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    func_type = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)
    function = func_type(table[method_index])
    return function(pointer, *args)


def _release(pointer):
    if pointer and pointer.value:
        _invoke(pointer, 2, [])


def choose_folder(initial=None, file_mode=False):
    """Select an existing filesystem directory via IFileOpenDialog/FOS_PICKFOLDERS.

    Return None on Cancel; raise OSError only on a genuine failure. This runs
    inside a dedicated process so COM apartment and process lifetime are safe.
    """
    if sys.platform != 'win32':
        raise RuntimeError('Native Windows directory dialog is only available on Windows')
    ole32 = ctypes.WinDLL('ole32')
    shell32 = ctypes.WinDLL('shell32')
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoCreateInstance.argtypes = [ctypes.POINTER(GUID), ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    ole32.CoCreateInstance.restype = ctypes.c_long
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    shell32.SHCreateItemFromParsingName.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    shell32.SHCreateItemFromParsingName.restype = ctypes.c_long

    initialized = False
    dlg = ctypes.c_void_p()
    result = ctypes.c_void_p()
    try:
        _ok(ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED), 'CoInitializeEx')
        initialized = True
        clsid = GUID.parse('DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7')
        iid = GUID.parse('D57C7288-D4AD-4768-BE02-9D969532D960')
        _ok(ole32.CoCreateInstance(ctypes.byref(clsid), None, CLSCTX_INPROC_SERVER,
                                   ctypes.byref(iid), ctypes.byref(dlg)), 'CoCreateInstance FileOpenDialog')
        opts = ctypes.c_uint32()
        _ok(_invoke(dlg, 10, [ctypes.POINTER(ctypes.c_uint32)], ctypes.byref(opts)), 'GetOptions')
        _ok(_invoke(dlg, 9, [ctypes.c_uint32], opts.value | FOS_FORCEFILESYSTEM | (0 if file_mode else FOS_PICKFOLDERS)), 'SetOptions')
        _ok(_invoke(dlg, 17, [ctypes.c_wchar_p], ('RenderFarm Studio – Safetensors auswählen' if file_mode else 'RenderFarm Studio – Ordner auswählen')), 'SetTitle')

        # An initial *existing* folder (including UNC paths) is optional.
        if initial:
            folder = ctypes.c_void_p()
            iid_item = GUID.parse('43826D1E-E718-42EE-BC55-A1E261C37BFE')
            try:
                hr = shell32.SHCreateItemFromParsingName(str(initial), None, ctypes.byref(iid_item), ctypes.byref(folder))
                if (hr & 0x80000000) == 0 and folder.value:
                    _invoke(dlg, 12, [ctypes.c_void_p], folder)  # SetFolder
            finally:
                _release(folder)
        hr = _invoke(dlg, 3, [ctypes.c_void_p], None)  # IModalWindow.Show
        if (hr & 0xFFFFFFFF) == ERROR_CANCELLED:
            return None
        _ok(hr, 'FileOpenDialog.Show')
        _ok(_invoke(dlg, 20, [ctypes.POINTER(ctypes.c_void_p)], ctypes.byref(result)), 'GetResult')
        path = ctypes.c_void_p()
        try:
            _ok(_invoke(result, 5, [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                        SIGDN_FILESYSPATH, ctypes.byref(path)), 'IShellItem.GetDisplayName')
            return ctypes.wstring_at(path.value)
        finally:
            if path.value:
                ole32.CoTaskMemFree(path)
    finally:
        _release(result)
        _release(dlg)
        if initialized:
            ole32.CoUninitialize()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        path = choose_folder(argv[0] if argv else str(Path.home()), '--model-file' in argv[1:])
        if not path:
            return 1
        print(path, flush=True)
        return 0
    except Exception as exc:
        print('DIALOG_ERROR: ' + str(exc), file=sys.stderr, flush=True)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
