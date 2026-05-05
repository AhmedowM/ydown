import os
import sys
from pathlib import Path
import yt_dlp

class YDownLogger:
    def __init__(self, log_file=None):
        if log_file is None:
            log_dir = Path.home() / ".ydown"
            log_dir.mkdir(parents=True, exist_ok=True)
            self.log_file = log_dir / "ydown.log"
        else:
            self.log_file = Path(log_file).absolute()

        self.downloaded_files = []
        with open(self.log_file, "w", encoding="utf-8") as f:
            f.write("--- Session started ---\n")

    def _log_to_file(self, msg):
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except Exception:
            pass

    def debug(self, msg):
        self._log_to_file(f"DEBUG: {msg}")
        if msg.startswith('[download] Destination: '):
            file = msg.replace('[download] Destination: ', '').strip()
            self.downloaded_files.append(file)
        
        if '[download]' in msg and '%' in msg:
            sys.stdout.write(f"\r\033[K{msg}")
            sys.stdout.flush()

    def warning(self, msg):
        self._log_to_file(f"WARNING: {msg}")
        sys.stdout.write(f"\n  ⚠️ {msg}\n")
        sys.stdout.flush()

    def error(self, msg):
        self._log_to_file(f"ERROR: {msg}")
        sys.stdout.write(f"\n  ❌ {msg}\n")
        sys.stdout.flush()

    def info(self, msg):
        self._log_to_file(f"INFO: {msg}")

    def clear_line(self):
        sys.stdout.write("\r\033[K")
        sys.stdout.flush()

class Downloader:
    def __init__(self, dryrun=False, logger=None, subtitles=False):
        self.dryrun = dryrun
        self.logger = logger or YDownLogger()
        self.subtitles = subtitles
        self.dir = Path.home() / ".ydown"
        self.archive_dir = None
        
        # Centralized archive location
        # self.archive_dir = Path.home() / ".ydown"
        self.dir.mkdir(parents=True, exist_ok=True)

    def get_common_opts(self, output_dir):
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        opts = {
            'ignoreerrors': True,
            'no_warnings': True,
            'download_archive': str(self.archive_dir / "archive.txt"),
            'simulate': self.dryrun,
            'windowsfilenames': True,
            'logger': self.logger,
            'quiet': False,
            'writesubtitles': self.subtitles,
            'writeautomaticsub': self.subtitles,
            'js_runtimes': {'node': {}},
        }
        if self.subtitles:
            opts['postprocessors'] = opts.get('postprocessors', [])
            opts['postprocessors'].append({'key': 'FFmpegEmbedSubtitle'})
        return opts

    def download(self, links, output_dir, ydl_opts):
        opts = {**self.get_common_opts(output_dir), **ydl_opts}
        
        def progress_hook(d):
            if d['status'] == 'finished':
                self.logger.downloaded_files.append(d['filename'])
        opts['progress_hooks'] = [progress_hook]
        
        with yt_dlp.YoutubeDL(opts) as ydl:
            for link in links:
                try:
                    info = ydl.extract_info(link, download=True)
                    if info:
                        expected = ydl.prepare_filename(info)
                        self.logger.downloaded_files.append(expected)
                except Exception as e:
                    self.logger.error(f"Error processing {link}: {e}")
                finally:
                    self.logger.clear_line()
        
        return []

class VideoDownloader(Downloader):
    def __init__(self, dryrun=False, logger=None, subtitles=False):
        super().__init__(dryrun, logger, subtitles)
        self.archive_dir = self.dir / "youtube"
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    def run(self, links, quality='1080'):
        # Use user's Downloads folder
        downloads_dir = Path.home() / "Downloads" / "ydown" / "Videos"
        format_str = 'bestvideo+bestaudio/best' if quality == 'best' else \
                     f'bestvideo[height={quality}]+bestaudio/best[height={quality}]/best'

        ydl_opts = {
            'format': format_str,
            'merge_output_format': 'mp4',
            'outtmpl': str(downloads_dir / '%(title).80s.%(ext)s'),
        }
        return self.download(links, downloads_dir, ydl_opts)

class MusicDownloader(Downloader):
    def __init__(self, dryrun=False, logger=None, subtitles=False):
        super().__init__(dryrun, logger, subtitles)
        self.archive_dir = self.dir / "youtube_music"
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    def run(self, links, audio_format='mp3', quality='0'):
        # Use user's Downloads folder
        downloads_dir = Path.home() / "Downloads" / "ydown" / "Music"
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': str(downloads_dir / '%(artist,uploader)s - %(title).80s.%(ext)s'),
        }
        
        common_opts = self.get_common_opts(downloads_dir)
        postprocessors = common_opts.get('postprocessors', [])
        postprocessors.extend([
            {
                'key': 'FFmpegExtractAudio',
                'preferredcodec': audio_format,
                'preferredquality': quality
            },
            {'key': 'FFmpegMetadata'},
            {'key': 'EmbedThumbnail'}
        ])
        
        ydl_opts['postprocessors'] = postprocessors
        ydl_opts['writethumbnail'] = True
        
        return self.download(links, downloads_dir, ydl_opts)
