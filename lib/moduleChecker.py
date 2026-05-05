import importlib.util, sys, subprocess, json, os

def clearConsole():
    command = 'clear'
    if os.name in ('nt', 'dos'):
        command = 'cls'
    os.system(command)

def readFileJson(file):
    with open(file, 'r') as f:
        return json.loads(f.read())

def writeFileJson(obj, file):
    with open(file, "w") as outfile:
        outfile.write(json.dumps(obj, indent=4))

def checkModules(name):
    pkg_name    = name.split('==')[0]
    import_name = pkg_name.replace('-', '_')

    # Cek apakah sudah ada di sys.modules
    if import_name in sys.modules:
        ver = getattr(sys.modules[import_name], '__version__', 'ok')
        print(f"  {pkg_name!r} ✔️  ({ver})")
        return

    spec = importlib.util.find_spec(import_name)
    if spec is not None:
        print(f"  {pkg_name!r} ✔️")
    else:
        print(f"  {pkg_name!r} tidak ditemukan, install... ⚠️")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", name, "--quiet"],
                stderr=subprocess.DEVNULL
            )
            print(f"  {pkg_name!r} berhasil diinstall ✔️")
        except Exception as e:
            print(f"  {pkg_name!r} gagal install: {e}")
