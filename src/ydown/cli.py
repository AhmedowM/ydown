import argparse
import os
from pathlib import Path
from .utils import Utils
from .parser import LinksParser
from .downloader import VideoDownloader, MusicDownloader, YDownLogger
from .bundler import Bundler
from . import __version__

class YDownCLI:
    def __init__(self):
        self.parser = argparse.ArgumentParser(description="Lean video & music downloader.")
        self.parser.add_argument('--version', action='version', version=f'ydown v{__version__} (%(prog)s)')
        self.parser.add_argument('--format', '-f', default='1080')
        self.parser.add_argument('--audio-format', default='mp3')
        self.parser.add_argument('--quality', '-q', default='0')
        self.parser.add_argument('--dryrun', action='store_true')
        self.parser.add_argument('--bundle', help='Bundle name')
        self.parser.add_argument('--delete', action='store_true')
        self.parser.add_argument('--links', default=None)
        self.parser.add_argument('--subtitles', '-s', action='store_true', help='Download and embed subtitles')

    def run(self):
        args = self.parser.parse_args()
        sessions = LinksParser(args.links).parse()
        
        # Share one logger for the entire CLI session
        logger = YDownLogger()
        
        video_dl = VideoDownloader(
            dryrun=args.dryrun, 
            logger=logger,
            subtitles=args.subtitles
        )
        music_dl = MusicDownloader(
            dryrun=args.dryrun, 
            logger=logger,
            subtitles=args.subtitles
        )
        bundler = Bundler(delete_after=args.delete)

        for session in sessions:
            links = session['links']
            opts = session['opts']
            
            # Subtitles override
            subtitles = opts.get('subtitles', str(args.subtitles)).lower() == 'true' if 'subtitles' in opts else args.subtitles
            
            video_dl.subtitles = subtitles
            music_dl.subtitles = subtitles

            session_bundle = opts.get('bundle', args.bundle)
            if session_bundle and '_' not in session_bundle:
                 session_bundle = f"{session_bundle}_{Utils.get_timestamp()}"

            v_links = [l for l in links if Utils.get_site(l) == 'video']
            m_links = [l for l in links if Utils.get_site(l) == 'music']

            # Clear logger's files list for each session so bundling is per-session
            logger.downloaded_files = []

            if v_links:
                print(f"📺 Processing {len(v_links)} videos...")
                video_dl.run(v_links, quality=opts.get('format', args.format))

            if m_links:
                print(f"🎵 Processing {len(m_links)} tracks...")
                music_dl.run(m_links, 
                             audio_format=opts.get('audio_format', args.audio_format),
                             quality=opts.get('quality', args.quality))

            if session_bundle and logger.downloaded_files and not args.dryrun:
                # Resolve real paths after download/archive hits
                real_files = []
                for f in set(logger.downloaded_files):
                    if not f: continue
                    if os.path.exists(f):
                        real_files.append(os.path.abspath(f))
                    else:
                        base = os.path.splitext(f)[0]
                        for ext in ['.mp3', '.m4a', '.opus', '.flac', '.wav', '.mp4', '.mkv']:
                            if os.path.exists(base + ext):
                                real_files.append(os.path.abspath(base + ext))
                                break
                
                if real_files:
                    # Save bundle in user's Downloads folder as well
                    bundle_path = Path.home() / "Downloads" / "ydown" / session_bundle
                    bundle_path.parent.mkdir(parents=True, exist_ok=True)
                    bundler.bundle(list(set(real_files)), str(bundle_path))

def main():
    YDownCLI().run()
if __name__ == "__main__":
    main()
