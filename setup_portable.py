import os
import sys
import subprocess
import urllib.request
import zipfile
import shutil

# 配置
PYTHON_VERSION = "3.12.9"
PYTHON_ARCH = "amd64"
PORTABLE_DIR = os.path.join(os.getcwd(), "python_runtime")
DL_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-{PYTHON_ARCH}.zip"
GET_PIP_URL = "https://bootstrap.pypa.io/get-pip.py"

def setup():
    if not os.path.exists(PORTABLE_DIR):
        os.makedirs(PORTABLE_DIR)
        print(f"建立資料夾: {PORTABLE_DIR}")

    # 1. 下載 Python Embedded
    zip_path = os.path.join(PORTABLE_DIR, "python_embed.zip")
    if not os.path.exists(os.path.join(PORTABLE_DIR, "python.exe")):
        print(f"正在從官方下載 Python {PYTHON_VERSION} 嵌入式版本...")
        urllib.request.urlretrieve(DL_URL, zip_path)
        
        print("正在解壓縮...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(PORTABLE_DIR)
        os.remove(zip_path)
    else:
        print("Python 執行檔已存在，略過下載。")

    # 2. 修改 ._pth 檔案以啟用 site-packages (這是嵌入式版本的關鍵)
    pth_file = None
    for f in os.listdir(PORTABLE_DIR):
        if f.endswith("._pth"):
            pth_file = os.path.join(PORTABLE_DIR, f)
            break
    
    if pth_file:
        print(f"配置 {pth_file} 以啟用外部套件庫...")
        with open(pth_file, 'w') as f:
            f.write(".\n")
            f.write("python312.zip\n")
            f.write("Lib\n")
            f.write("Lib/site-packages\n")
            f.write("import site\n")

    # 3. 安裝 pip
    python_exe = os.path.join(PORTABLE_DIR, "python.exe")
    pip_script = os.path.join(PORTABLE_DIR, "get-pip.py")
    if not os.path.exists(os.path.join(PORTABLE_DIR, "Scripts", "pip.exe")):
        print("正在獲取並安裝 pip...")
        urllib.request.urlretrieve(GET_PIP_URL, pip_script)
        subprocess.check_call([python_exe, pip_script])
        os.remove(pip_script)

    # 4. 補全 Tkinter (嵌入式版本預設沒有 GUI)
    print("正在檢查並補全 Tkinter GUI 組件...")
    # 定位系統中的 Python 路徑 (從當前執行的 Python 獲取)
    import tkinter
    sys_python_lib = os.path.dirname(os.path.dirname(tkinter.__file__))
    sys_python_root = os.path.dirname(sys_python_lib)
    sys_python_dlls = os.path.join(sys_python_root, "DLLs")
    sys_tcl_root = os.path.join(sys_python_root, "tcl")

    # 複製 DLLs
    for dll in ["_tkinter.pyd", "tcl86t.dll", "tk86t.dll"]:
        src = os.path.join(sys_python_dlls, dll)
        if os.path.exists(src):
            shutil.copy2(src, PORTABLE_DIR)
        else:
            # 有些版本可能直接在根目錄
            src_root = os.path.join(sys_python_root, dll)
            if os.path.exists(src_root):
                shutil.copy2(src_root, PORTABLE_DIR)

    # 複製 Lib/tkinter
    dest_tkinter_lib = os.path.join(PORTABLE_DIR, "Lib", "tkinter")
    if not os.path.exists(dest_tkinter_lib):
        shutil.copytree(os.path.join(sys_python_lib, "tkinter"), dest_tkinter_lib)

    # 複製 tcl 資料夾
    dest_tcl = os.path.join(PORTABLE_DIR, "tcl")
    if not os.path.exists(dest_tcl) and os.path.exists(sys_tcl_root):
        shutil.copytree(sys_tcl_root, dest_tcl)

    # 5. 安裝必要套件
    print("正在安裝下載器必要套件 (yt-dlp[default], requests, mutagen, ttkbootstrap...)...")
    subprocess.check_call([python_exe, "-m", "pip", "install", "yt-dlp[default]", "requests", "mutagen", "pycryptodomex", "ttkbootstrap"])
    
    # 6. 從 Master 更新 yt-dlp (確保破解方案最新)
    print("正在同步 yt-dlp GitHub 最新版本...")
    subprocess.check_call([python_exe, "-m", "pip", "install", "--upgrade", "https://github.com/yt-dlp/yt-dlp/archive/master.zip"])

    print("\n--- 可攜式環境建立完成！ ---")
    print(f"Python 存放路徑: {PORTABLE_DIR}")

if __name__ == "__main__":
    setup()
