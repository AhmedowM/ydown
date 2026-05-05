from datetime import datetime

class Utils:
    @staticmethod
    def get_timestamp() -> str:
        return datetime.now().strftime('%y%m%d_%H%M')

    @staticmethod
    def get_site(link: str) -> str:
        if 'music.youtube.com' in link:
            return 'music'
        if 'youtube.com' in link or 'youtu.be' in link:
            return 'video'
        return 'unknown'
