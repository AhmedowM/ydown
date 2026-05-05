import os
import zipfile

class Bundler:
    def __init__(self, delete_after=False):
        self.delete_after = delete_after

    def bundle(self, file_list, archive_name):
        if not file_list: return
        
        zip_path = f"{archive_name}.zip"
        print(f"\n📦 Bundling into {zip_path}...")
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for f in file_list:
                if os.path.exists(f):
                    zf.write(f, arcname=os.path.basename(f))
                    if self.delete_after:
                        try: os.remove(f)
                        except: pass
        print("Done.")
