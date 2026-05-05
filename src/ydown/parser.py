from .utils import Utils

class LinksParser:
    def __init__(self, file_path):
        self.file_path = file_path

    def parse(self):
        sessions = []
        current_links = []
        current_opts = {}

        if not self.file_path:
            print("No file provided for parsing.")
            return []
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line: continue
                    
                    if line.startswith('#'):
                        if current_links:
                            sessions.append({'links': current_links, 'opts': current_opts.copy()})
                            current_links = []
                        
                        # Parse simple key=value; key2=value2
                        for part in line[1:].split(';'):
                            if '=' in part:
                                k, v = part.split('=', 1)
                                current_opts[k.strip()] = v.strip()
                            elif part.strip() == 'reset':
                                current_opts = {}
                    else:
                        current_links.append(line)
                
                if current_links:
                    sessions.append({'links': current_links, 'opts': current_opts})
        except FileNotFoundError:
            print(f"File not found: {self.file_path}")
            
        return sessions
